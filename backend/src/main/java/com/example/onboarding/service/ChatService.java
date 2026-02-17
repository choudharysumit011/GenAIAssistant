package com.example.onboarding.service;

import com.example.onboarding.dto.*;
import com.example.onboarding.model.ChatMessage;
import com.example.onboarding.model.ChatSession;
import com.example.onboarding.model.Feedback;
import com.example.onboarding.model.User;
import com.example.onboarding.repository.ChatMessageRepository;
import com.example.onboarding.repository.ChatSessionRepository;
import com.example.onboarding.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Slf4j
public class ChatService {

        private final ChatSessionRepository chatSessionRepository;
        private final ChatMessageRepository chatMessageRepository;
        private final UserRepository userRepository;
        private final RestTemplate restTemplate = new RestTemplate();

        @Value("${ai.service.url:http://localhost:8000}")
        private String aiServiceUrl;

        public ChatResponseDto processChat(ChatRequestDto request, String username) {
                log.info("Processing chat for user: {}", username);
                User user = userRepository.findByUsername(username)
                                .orElseThrow(() -> new RuntimeException("User not found"));

                ChatSession session = null;
                if (request.getSessionId() != null) {
                        session = chatSessionRepository.findById(request.getSessionId())
                                        .orElseThrow(() -> new RuntimeException("Session not found"));
                }

                // Prepare AI Request History
                List<AiChatRequestDto.MessageDto> history = new ArrayList<>();
                if (session != null) {
                        List<ChatMessage> previousMessages = chatMessageRepository
                                        .findBySessionOrderByTimestampAsc(session);
                        // Filter out shortcut messages from LLM context
                        List<ChatMessage> meaningfulMessages = previousMessages.stream()
                                        .filter(msg -> !msg.isShortcut())
                                        .collect(Collectors.toList());
                        // Take last 10 meaningful messages for context
                        int start = Math.max(0, meaningfulMessages.size() - 10);
                        history = meaningfulMessages.subList(start, meaningfulMessages.size()).stream()
                                        .map(msg -> AiChatRequestDto.MessageDto.builder()
                                                        .role(msg.getRole())
                                                        .content(msg.getContent())
                                                        .build())
                                        .collect(Collectors.toList());
                }

                List<AiChatRequestDto.AttachmentDto> aiAttachments = new ArrayList<>();
                if (request.getAttachments() != null) {
                        aiAttachments = request.getAttachments().stream()
                                        .map(att -> AiChatRequestDto.AttachmentDto.builder()
                                                        .filename(att.getFilename())
                                                        .content(att.getContent())
                                                        .type(att.getType())
                                                        .build())
                                        .collect(Collectors.toList());
                }

                AiChatRequestDto aiRequest = AiChatRequestDto.builder()
                                .query(request.getMessage())
                                .history(history)
                                .attachments(aiAttachments)
                                .build();

                // Call AI Service
                AiChatResponseDto aiResponse;
                try {
                        log.info("Calling AI service at: {}", aiServiceUrl);
                        aiResponse = restTemplate.postForObject(
                                        aiServiceUrl + "/chat",
                                        aiRequest,
                                        AiChatResponseDto.class);
                } catch (Exception e) {
                        log.error("AI Service unavailable", e);
                        throw new RuntimeException("AI Service unavailable: " + e.getMessage());
                }

                if (aiResponse == null) {
                        log.error("Failed to get response from AI service");
                        throw new RuntimeException("Failed to get response from AI service");
                }

                // Handle Shortcuts (Ephemeral messages)
                if (aiResponse.isShortcut()) {
                        log.info("NLU Shortcut detected (intent: {}). Skipping database persistence.",
                                        aiResponse.getIntent());
                        return ChatResponseDto.builder()
                                        .sessionId(session != null ? session.getId() : null)
                                        .answer(aiResponse.getAnswer())
                                        .citations(aiResponse.getCitations())
                                        .isShortcut(true)
                                        .intent(aiResponse.getIntent())
                                        .build();
                }

                // Create session if it doesn't exist (deferred creation)
                if (session == null) {
                        session = ChatSession.builder()
                                        .user(user)
                                        .title(request.getMessage().length() > 30
                                                        ? request.getMessage().substring(0, 30) + "..."
                                                        : request.getMessage())
                                        .createdAt(java.time.LocalDateTime.now())
                                        .build();
                }
                session.setUpdatedAt(java.time.LocalDateTime.now());

                // Check for unfound queries
                boolean isUnfound = aiResponse.isUnfound();
                String answer = aiResponse.getAnswer();
                if (answer.contains("I could not find the answer") ||
                                answer.contains("Document search failed") ||
                                answer.contains("I don't have information") ||
                                answer.contains("not in my knowledge base") ||
                                answer.contains("outside my knowledge")) {
                        isUnfound = true;
                }

                if (isUnfound) {
                        session.getUnfoundQueries().add(request.getMessage());
                }
                session = chatSessionRepository.save(session);

                // Save User Message
                ChatMessage userMessage = ChatMessage.builder()
                                .session(session)
                                .role("user")
                                .content(request.getMessage())
                                .timestamp(java.time.LocalDateTime.now())
                                .build();
                chatMessageRepository.save(userMessage);

                // Save AI Message
                ChatMessage aiMessage = ChatMessage.builder()
                                .session(session)
                                .role("assistant")
                                .content(aiResponse.getAnswer())
                                .isUnfound(isUnfound)
                                .isShortcut(false)
                                .detectedIntent(aiResponse.getIntent())
                                .missingInfo(aiResponse.getMissingInfo())
                                .userQuery(request.getMessage())
                                .timestamp(java.time.LocalDateTime.now())
                                .build();
                aiMessage = chatMessageRepository.save(aiMessage);

                log.info("Saved meaningful chat exchange in session: {}", session.getId());

                return ChatResponseDto.builder()
                                .sessionId(session.getId())
                                .messageId(aiMessage.getId())
                                .answer(aiResponse.getAnswer())
                                .citations(aiResponse.getCitations())
                                .unfound(isUnfound)
                                .isShortcut(false)
                                .intent(aiResponse.getIntent())
                                .build();
        }

        public List<ChatSession> getUserSessions(String username) {
                User user = userRepository.findByUsername(username)
                                .orElseThrow(() -> new RuntimeException("User not found"));
                return chatSessionRepository.findByUserOrderByUpdatedAtDesc(user);
        }

        public List<ChatMessage> getSessionMessages(String sessionId, String username) {
                ChatSession session = chatSessionRepository.findById(sessionId)
                                .orElseThrow(() -> new RuntimeException("Session not found"));

                if (!session.getUser().getUsername().equals(username)) {
                        log.warn("Unauthorized access attempt to session {} by user {}", sessionId, username);
                        throw new RuntimeException("Unauthorized: User does not own this session");
                }

                return chatMessageRepository.findBySessionOrderByTimestampAsc(session);
        }

        public void submitFeedback(String messageId, Feedback feedback, String username) {
                ChatMessage message = chatMessageRepository.findById(messageId)
                                .orElseThrow(() -> new RuntimeException("Message not found"));

                // Verify user owns the session
                if (!message.getSession().getUser().getUsername().equals(username)) {
                        log.warn("Unauthorized feedback submission for message {} by user {}", messageId, username);
                        throw new RuntimeException("Unauthorized");
                }

                message.setFeedback(feedback);
                chatMessageRepository.save(message);
        }

        public List<ChatMessage> getUserFeedback(String username) {
                User user = userRepository.findByUsername(username)
                                .orElseThrow(() -> new RuntimeException("User not found"));
                List<ChatSession> sessions = chatSessionRepository.findByUserOrderByUpdatedAtDesc(user);
                if (sessions.isEmpty()) {
                        return new ArrayList<>();
                }
                return chatMessageRepository.findBySessionInAndFeedbackNotNull(sessions);
        }
}
