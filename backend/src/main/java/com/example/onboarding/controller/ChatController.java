package com.example.onboarding.controller;

import com.example.onboarding.dto.ChatRequestDto;
import com.example.onboarding.dto.ChatResponseDto;
import com.example.onboarding.model.ChatMessage;
import com.example.onboarding.model.ChatSession;
import com.example.onboarding.model.Feedback;
import com.example.onboarding.service.ChatService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/chat")
@RequiredArgsConstructor
@Slf4j
public class ChatController {

    private final ChatService chatService;

    @PostMapping
    public ResponseEntity<ChatResponseDto> chat(
            @RequestBody ChatRequestDto request,
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Received chat request from user: {}", userDetails.getUsername());
        try {
            return ResponseEntity.ok(chatService.processChat(request, userDetails.getUsername()));
        } catch (Exception e) {
            log.error("Error processing chat request", e);
            throw e;
        }
    }

    @GetMapping("/sessions")
    public ResponseEntity<List<ChatSession>> getUserSessions(
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Fetching sessions for user: {}", userDetails.getUsername());
        return ResponseEntity.ok(chatService.getUserSessions(userDetails.getUsername()));
    }

    @GetMapping("/sessions/{sessionId}/messages")
    public ResponseEntity<List<ChatMessage>> getSessionMessages(
            @PathVariable String sessionId,
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Fetching messages for session: {} by user: {}", sessionId, userDetails.getUsername());
        return ResponseEntity.ok(chatService.getSessionMessages(sessionId, userDetails.getUsername()));
    }

    @PostMapping("/messages/{messageId}/feedback")
    public ResponseEntity<Void> submitFeedback(
            @PathVariable String messageId,
            @RequestBody Feedback feedback,
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Submitting feedback for message: {} by user: {}", messageId, userDetails.getUsername());
        chatService.submitFeedback(messageId, feedback, userDetails.getUsername());
        return ResponseEntity.ok().build();
    }

    @GetMapping("/feedback")
    public ResponseEntity<List<ChatMessage>> getUserFeedback(
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Fetching feedback for user: {}", userDetails.getUsername());
        return ResponseEntity.ok(chatService.getUserFeedback(userDetails.getUsername()));
    }
}
