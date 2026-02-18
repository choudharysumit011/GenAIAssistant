"""
Context-Aware NLU Engine for the AI Service.

Lightweight intent classifier that:
- Detects 15+ conversational intents using keyword scoring + regex
- Tracks conversation context (was the last answer successful? from LLM?)
- Generates context-appropriate responses without LLM calls
- Handles mixed intents: "thanks, also tell me about policies" → forward to RAG
- Saves tokens by catching common conversational exchanges

No external ML dependencies — just intelligent pattern matching.
"""

import logging
import re
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

logger = logging.getLogger(__name__)


# ─── Intent Definitions ─────────────────────────────────

class Intent(Enum):
    """All recognized conversational intents."""
    GREETING = "greeting"
    FAREWELL = "farewell"
    THANKS = "thanks"
    APOLOGY = "apology"
    FRUSTRATION = "frustration"
    SADNESS = "sadness"
    CONFUSION = "confusion"
    EXCITEMENT = "excitement"
    AFFIRMATION = "affirmation"
    NEGATION = "negation"
    HELP = "help"
    IDENTITY = "identity"
    REPEAT = "repeat"
    CLARIFY = "clarify"
    SMALLTALK = "smalltalk"
    KNOWLEDGE = "knowledge"  # Needs RAG — not a shortcut


# ─── Intent Patterns ────────────────────────────────────

# Each pattern group: (compiled_regex, weight)
# Higher weight = more confident match
_INTENT_PATTERNS: dict[Intent, list[Tuple[re.Pattern, float]]] = {
    Intent.GREETING: [
        (re.compile(r"^(hi|hey|hello|howdy|yo|hiya|sup)\b", re.I), 1.0),
        (re.compile(r"^good\s+(morning|afternoon|evening|day)\b", re.I), 1.0),
        (re.compile(r"^(what'?s\s+up|how\s+are\s+you|how'?s\s+it\s+going)", re.I), 0.9),
        (re.compile(r"^(greetings|salutations|namaste)", re.I), 1.0),
    ],
    Intent.FAREWELL: [
        (re.compile(r"^(bye|goodbye|see\s+you|take\s+care|later|peace|ciao)\b", re.I), 1.0),
        (re.compile(r"^(good\s*night|gotta\s+go|signing\s+off|ttyl)\b", re.I), 1.0),
        (re.compile(r"\b(that'?s\s+all|nothing\s+else|all\s+done|i'?m\s+done)\b", re.I), 0.8),
    ],
    Intent.THANKS: [
        (re.compile(r"^(thanks|thank\s+you|thx|ty|thanx|cheers|ta)\b", re.I), 1.0),
        (re.compile(r"\b(appreciate\s+it|much\s+appreciated|grateful)\b", re.I), 0.9),
        (re.compile(r"\b(thanks?\s+(a\s+lot|so\s+much|a\s+ton|a\s+bunch))\b", re.I), 1.0),
        (re.compile(r"^(perfect|great|awesome|wonderful|amazing|excellent|nice)\s*[!.]*$", re.I), 0.7),
        (re.compile(r"\b(that\s+helps?|very\s+helpful|super\s+helpful)\b", re.I), 0.9),
        (re.compile(r"\b(you'?re\s+(the\s+best|awesome|great|amazing))\b", re.I), 0.9),
    ],
    Intent.APOLOGY: [
        (re.compile(r"^(sorry|my\s+bad|pardon|excuse\s+me|apologies)\b", re.I), 0.9),
        (re.compile(r"\b(didn'?t\s+mean\s+to|my\s+mistake)\b", re.I), 0.8),
    ],
    Intent.FRUSTRATION: [
        (re.compile(r"\b(frustrated|annoyed|irritated|angry|mad|furious|pissed)\b", re.I), 1.0),
        (re.compile(r"\b(this\s+(sucks?|is\s+terrible|is\s+awful|is\s+bad|doesn'?t\s+work))\b", re.I), 0.9),
        (re.compile(r"\b(useless|waste\s+of\s+time|broken|stupid)\b", re.I), 0.8),
        (re.compile(r"\b(not\s+helping|can'?t\s+understand|makes?\s+no\s+sense)\b", re.I), 0.7),
        (re.compile(r"\b(ugh+|argh+|grr+|damn|wtf|omg)\b", re.I), 0.8),
        (re.compile(r"^[!?]{2,}$", re.I), 0.6),
    ],
    Intent.SADNESS: [
        (re.compile(r"\b(sad|disappointed|unhappy|upset|depressed|down|blue)\b", re.I), 0.9),
        (re.compile(r"\b(feeling\s+(low|bad|terrible|awful))\b", re.I), 0.9),
        (re.compile(r"\b(this\s+is\s+hard|struggling\s+with|having\s+trouble)\b", re.I), 0.7),
    ],
    Intent.CONFUSION: [
        (re.compile(r"\b(confused|don'?t\s+understand|what\s+do\s+you\s+mean|unclear|huh\??)\b", re.I), 0.9),
        (re.compile(r"\b(i'?m\s+lost|makes?\s+no\s+sense|can\s+you\s+explain)\b", re.I), 0.8),
        (re.compile(r"^\?+$", re.I), 0.7),
    ],
    Intent.EXCITEMENT: [
        (re.compile(r"\b(awesome|amazing|wow|fantastic|brilliant|love\s+it|great)\b", re.I), 0.7),
        (re.compile(r"\b(yay|woohoo|hurray|incredible)\b", re.I), 0.9),
        (re.compile(r"^[!]{2,}$", re.I), 0.5),
    ],
    Intent.AFFIRMATION: [
        (re.compile(r"^(yes|yeah|yep|yup|sure|ok|okay|alright|correct|right|exactly)\s*[!.]*$", re.I), 1.0),
        (re.compile(r"^(sounds\s+good|makes\s+sense|got\s+it|understood|i\s+see)\s*[!.]*$", re.I), 0.9),
        (re.compile(r"^(👍|✅|✓|yea|ya)\s*$", re.I), 0.9),
    ],
    Intent.NEGATION: [
        (re.compile(r"^(no|nope|nah|not\s+really|negative)\s*[!.]*$", re.I), 1.0),
        (re.compile(r"^(that'?s\s+not\s+(right|correct|what\s+i\s+asked))\b", re.I), 0.9),
        (re.compile(r"^(wrong|incorrect|nope)\s*[!.]*$", re.I), 0.9),
    ],
    Intent.HELP: [
        (re.compile(r"^(help|help\s+me|i\s+need\s+help)(\s+please)?\s*[!?]*$", re.I), 1.0),
        (re.compile(r"\b(what\s+can\s+you\s+(do|help)|how\s+can\s+you\s+help)\b", re.I), 0.9),
        (re.compile(r"\b(what\s+are\s+your\s+(capabilities|features|functions))\b", re.I), 0.9),
        (re.compile(r"\b(how\s+does\s+this\s+work|how\s+to\s+use)\b", re.I), 0.8),
        # New patterns for vague help requests
        (re.compile(r"^(can|could|will|would)\s+you\s+(please\s+)?help\s*(me|us)?\??$", re.I), 1.0),
        (re.compile(r"^you\s+can\s+help\s*(me|us)?\??$", re.I), 1.0),
        (re.compile(r"^(do|can)\s+you\s+assist\s*(me|us)?\??$", re.I), 1.0),
    ],
    Intent.IDENTITY: [
        (re.compile(r"\b(who\s+are\s+you|what\s+are\s+you|your\s+name|introduce\s+yourself)\b", re.I), 1.0),
        (re.compile(r"\b(are\s+you\s+(a\s+bot|ai|human|real))\b", re.I), 0.9),
        (re.compile(r"\b(what'?s\s+your\s+(name|purpose))\b", re.I), 0.9),
    ],
    Intent.REPEAT: [
        (re.compile(r"\b(repeat\s+that|say\s+(that|it)\s+again|come\s+again)\b", re.I), 1.0),
        (re.compile(r"\b(one\s+more\s+time|didn'?t\s+catch\s+that|pardon\??)\b", re.I), 0.8),
        (re.compile(r"^\?+$", re.I), 0.4),
    ],
    Intent.CLARIFY: [
        (re.compile(r"\b(what\s+do\s+you\s+mean|can\s+you\s+clarify|elaborate|explain\s+more)\b", re.I), 0.9),
        (re.compile(r"\b(be\s+more\s+specific|give\s+me\s+an?\s+example|in\s+detail)\b", re.I), 0.8),
        (re.compile(r"\b(tell\s+me\s+more|go\s+on|and\s*\??)\b", re.I), 0.7),
    ],
    Intent.SMALLTALK: [
        (re.compile(r"\b(how'?s\s+the\s+weather|what\s+time\s+is\s+it|tell\s+me\s+a\s+joke)\b", re.I), 0.9),
        (re.compile(r"\b(bored|lonely|just\s+chatting|nothing\s+much)\b", re.I), 0.7),
        (re.compile(r"^(lol|haha|lmao|rofl|😂|😄)\s*$", re.I), 0.8),
    ],
}

# ─── Knowledge Indicators ───────────────────────────────
# If the message contains these, it's likely a real question even if it
# starts with a greeting (e.g., "Hey, what's the leave policy?")

_KNOWLEDGE_INDICATORS = re.compile(
    r"\b("
    r"what|how|where|when|why|which|who|explain|tell\s+me\s+about|"
    r"guide|process|policy|procedure|setup|configure|install|access|"
    r"document|onboard|team|department|role|permission|leave|"
    r"salary|benefits|training|tool|software|password|email|"
    r"deadline|schedule|meeting|report|manager|hr|it\s+support"
    r")\b",
    re.IGNORECASE,
)

# Words that separate conversational intent from knowledge queries
_CONJUNCTION_SPLIT = re.compile(
    r"\b(also|but|and|by\s+the\s+way|btw|additionally|one\s+more\s+thing|quick\s+question)\b",
    re.IGNORECASE,
)


# ─── Conversation Context ───────────────────────────────

@dataclass
class ConversationContext:
    """Tracks the state of the conversation for context-aware responses."""
    last_intent: Optional[Intent] = None
    last_answer_was_llm: bool = False      # True if last answer came from LLM (not shortcut)
    last_answer_was_unfound: bool = False   # True if last answer was "not found"
    last_answer_was_shortcut: bool = False
    consecutive_shortcuts: int = 0          # How many shortcuts in a row
    total_messages: int = 0


# ─── Classification Result ──────────────────────────────

@dataclass
class NLUResult:
    """Result of NLU intent classification."""
    intent: Intent
    confidence: float
    is_shortcut: bool         # True if we can respond without LLM
    response: Optional[str]   # Pre-built response (if shortcut)
    has_knowledge_query: bool  # True if there's also a knowledge question embedded
    knowledge_part: str = ""   # The knowledge question extracted from mixed-intent input


# ─── Context-Aware Response Templates ───────────────────

def _get_response(intent: Intent, ctx: ConversationContext) -> str:
    """Generate context-aware response based on intent and conversation state."""
    responses = {
        Intent.GREETING: [
            "👋 Hello! I'm your onboarding assistant. Ask me anything about company policies, processes, or your setup!",
            "Hey there! How can I help you today? I can answer questions about onboarding, policies, and more.",
            "Hi! Welcome — I'm here to help with your onboarding journey. What would you like to know?",
        ],
        Intent.FAREWELL: {
            "after_help": "Goodbye! Glad I could help — feel free to come back anytime! 👋",
            "default": "See you later! Don't hesitate to ask if you need anything. 👋",
        },
        Intent.THANKS: {
            "after_llm":     "You're welcome! Happy to help 😊 Let me know if you have more questions.",
            "after_unfound": "No worries! I wish I could've found a better answer. Try rephrasing, or I can pass your question to HR.",
            "after_shortcut": "Happy to help! Got any questions about onboarding?",
            "default":        "You're welcome! Is there anything else I can help with?",
        },
        Intent.APOLOGY: [
            "No worries at all! How can I help you?",
            "That's perfectly fine! What would you like to know?",
        ],
        Intent.FRUSTRATION: {
            "after_unfound": "I understand your frustration, and I'm sorry I couldn't find that information. Let me try a different approach — could you rephrase your question? Or I can flag this for the HR team.",
            "default": "I'm sorry you're having a tough time. I want to help — could you tell me specifically what you're looking for? I'll do my best to find the answer.",
        },
        Intent.SADNESS: [
            "I'm sorry to hear that. I'm here to help however I can. What's on your mind?",
            "That sounds tough. Let me know what you need — even if it's just pointing you to the right person to talk to.",
        ],
        Intent.CONFUSION: {
            "after_llm": "I'm sorry that wasn't clear! Let me try to explain it differently. Could you tell me which part confused you?",
            "default": "No problem — I'm happy to explain! What specifically would you like clarified?",
        },
        Intent.EXCITEMENT: [
            "That's great to hear! 🎉 Anything else I can help with?",
            "Glad you're excited! Let me know if you need anything else!",
        ],
        Intent.AFFIRMATION: {
            "after_llm":     "Great! Let me know if you have any other questions.",
            "after_shortcut": "👍 Anything else I can help with?",
            "default":        "Got it! What else would you like to know?",
        },
        Intent.NEGATION: {
            "after_llm": "Sorry about that! Could you tell me what you were looking for? I'll try to give a better answer.",
            "after_unfound": "I understand — let me try differently. Can you rephrase what you need?",
            "default": "Okay, no problem. What can I help you with?",
        },
        Intent.HELP: [
            "I can help with:\n• 📋 Company policies & procedures\n• 🏢 Onboarding steps & checklists\n• 💻 IT setup & tool access\n• 👥 Team structure & contacts\n• 📄 Document search\n\nJust ask me anything!",
        ],
        Intent.IDENTITY: [
            "I'm the Onboarding Assistant 🤖 — an AI designed to help you navigate your onboarding process. I can answer questions about company policies, procedures, tools, and more based on your organization's documentation.",
        ],
        Intent.REPEAT: {
            "after_llm": "Sure! Let me share that information again.",  # Actual repeat handled by RAG cache
            "default": "I'd be happy to repeat — but I'm not sure what to repeat! Could you ask your question again?",
        },
        Intent.CLARIFY: {
            "after_llm": "Of course! What part would you like me to explain in more detail?",
            "default": "I'd be happy to clarify — what specifically would you like more detail on?",
        },
        Intent.SMALLTALK: [
            "😄 I appreciate the chat! But I work best when answering questions about onboarding and company info. What can I help you with?",
        ],
    }

    template = responses.get(intent, ["I'm here to help! What would you like to know?"])

    if isinstance(template, dict):
        # Context-aware selection
        if ctx.last_answer_was_llm and "after_llm" in template:
            return template["after_llm"]
        elif ctx.last_answer_was_unfound and "after_unfound" in template:
            return template["after_unfound"]
        elif ctx.last_answer_was_shortcut and "after_shortcut" in template:
            return template["after_shortcut"]
        elif ctx.last_answer_was_llm and "after_help" in template:
            return template["after_help"]
        return template.get("default", list(template.values())[0])
    elif isinstance(template, list):
        # Rotate through responses based on message count for variety
        return template[ctx.total_messages % len(template)]

    return template


# ─── NLU Classifier ─────────────────────────────────────

class NLU:
    """
    Context-aware NLU classifier.

    Classifies user messages into intents, determines if LLM call
    can be skipped, and generates context-appropriate responses.
    """

    def __init__(self, confidence_threshold: float = 0.6):
        self._threshold = confidence_threshold

    def classify(
        self,
        message: str,
        context: Optional[ConversationContext] = None,
    ) -> NLUResult:
        """
        Classify a message and determine if it needs LLM.

        Args:
            message: The user's input message
            context: Current conversation state (for context-aware responses)

        Returns:
            NLUResult with intent, confidence, and optional shortcut response
        """
        ctx = context or ConversationContext()
        clean = message.strip()

        if not clean:
            return NLUResult(
                intent=Intent.KNOWLEDGE,
                confidence=0.0,
                is_shortcut=False,
                response=None,
                has_knowledge_query=False,
            )

        # --- Check for mixed intent (e.g., "thanks, what's the leave policy?") ---
        knowledge_part = ""
        has_knowledge_query = bool(_KNOWLEDGE_INDICATORS.search(clean))
        
        # If there's a conjunction splitting conversational + knowledge parts
        split_match = _CONJUNCTION_SPLIT.search(clean)
        if split_match and has_knowledge_query:
            # The part after the conjunction likely contains the knowledge query
            after_conjunction = clean[split_match.end():].strip()
            if _KNOWLEDGE_INDICATORS.search(after_conjunction):
                knowledge_part = after_conjunction
                # Only classify the conversational part
                clean_for_intent = clean[:split_match.start()].strip()
                if not clean_for_intent:
                    clean_for_intent = clean
            else:
                clean_for_intent = clean
        else:
            clean_for_intent = clean

        # --- Score all intents ---
        scores: dict[Intent, float] = {}
        for intent, patterns in _INTENT_PATTERNS.items():
            max_score = 0.0
            for regex, weight in patterns:
                if regex.search(clean_for_intent):
                    max_score = max(max_score, weight)
            if max_score > 0:
                scores[intent] = max_score

        # --- Determine best intent ---
        if not scores:
            # No conversational intent matched → it's a knowledge query
            return NLUResult(
                intent=Intent.KNOWLEDGE,
                confidence=0.0,
                is_shortcut=False,
                response=None,
                has_knowledge_query=True,
            )

        best_intent = max(scores, key=scores.get)
        best_confidence = scores[best_intent]

        # --- If there's a knowledge query embedded, forward to RAG ---
        if has_knowledge_query and knowledge_part:
            logger.info(
                "Mixed intent: %s + knowledge query (%s) → forwarding to RAG",
                best_intent.value, knowledge_part[:50],
            )
            return NLUResult(
                intent=best_intent,
                confidence=best_confidence,
                is_shortcut=False,
                response=None,
                has_knowledge_query=True,
                knowledge_part=knowledge_part,
            )

        # --- Pure knowledge query that also matched a conversational pattern ---
        # e.g., "how do I set up my email?" matches KNOWLEDGE_INDICATORS strongly
        if has_knowledge_query and best_confidence < 0.9:
            return NLUResult(
                intent=Intent.KNOWLEDGE,
                confidence=0.0,
                is_shortcut=False,
                response=None,
                has_knowledge_query=True,
            )

        # --- Confident conversational intent → shortcut ---
        if best_confidence >= self._threshold:
            response = _get_response(best_intent, ctx)
            logger.info(
                "NLU shortcut: intent=%s, confidence=%.2f, context=[last_llm=%s, last_unfound=%s]",
                best_intent.value, best_confidence,
                ctx.last_answer_was_llm, ctx.last_answer_was_unfound,
            )
            return NLUResult(
                intent=best_intent,
                confidence=best_confidence,
                is_shortcut=True,
                response=response,
                has_knowledge_query=False,
            )

        # --- Low confidence → treat as knowledge query ---
        return NLUResult(
            intent=best_intent,
            confidence=best_confidence,
            is_shortcut=False,
            response=None,
            has_knowledge_query=False,
        )
