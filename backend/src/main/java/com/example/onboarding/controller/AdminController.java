package com.example.onboarding.controller;

import com.example.onboarding.model.ChatMessage;
import com.example.onboarding.model.ChatSession;
import com.example.onboarding.service.AdminService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;

@RestController
@RequestMapping("/api/admin")
@RequiredArgsConstructor
@Slf4j
public class AdminController {

    private final AdminService adminService;

    @PostMapping("/knowledge")
    public ResponseEntity<String> uploadKnowledge(
            @RequestParam("file") MultipartFile file,
            @AuthenticationPrincipal UserDetails userDetails) throws IOException {
        log.info("Received knowledge upload request from user: {}", userDetails.getUsername());
        // Check if user is DEV
        boolean isDev = userDetails.getAuthorities().stream()
                .anyMatch(a -> a.getAuthority().equals("ROLE_DEV"));
        if (!isDev) {
            log.warn("Access denied for knowledge upload: User {} is not a DEV", userDetails.getUsername());
            return ResponseEntity.status(403).body("Access denied: User is not a DEV");
        }

        adminService.ingestKnowledge(file);
        log.info("Knowledge ingested successfully for user: {}", userDetails.getUsername());
        return ResponseEntity.ok("Knowledge ingested successfully");
    }

    @PostMapping("/ingest-web")
    public ResponseEntity<String> ingestWeb(
            @RequestBody com.example.onboarding.dto.WebIngestRequest request,
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Received web ingest request from user: {}", userDetails.getUsername());
        boolean isDev = userDetails.getAuthorities().stream()
                .anyMatch(a -> a.getAuthority().equals("ROLE_DEV"));
        if (!isDev) {
            return ResponseEntity.status(403).body("Access denied");
        }

        adminService.ingestWeb(request.getUrl());
        return ResponseEntity.ok("Web ingestion started");
    }

    @PostMapping("/ingest-api")
    public ResponseEntity<String> ingestApi(
            @RequestBody com.example.onboarding.dto.ApiIngestRequest request,
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Received API ingest request from user: {}", userDetails.getUsername());
        boolean isDev = userDetails.getAuthorities().stream()
                .anyMatch(a -> a.getAuthority().equals("ROLE_DEV"));
        if (!isDev) {
            return ResponseEntity.status(403).body("Access denied");
        }

        adminService.ingestApi(request.getUrl(), request.getMethod(), request.getHeaders(), request.getBody());
        return ResponseEntity.ok("API ingestion started");
    }

    @GetMapping("/unfound")
    public ResponseEntity<List<ChatMessage>> getUnfoundMessages(
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Fetching unfound messages for user: {}", userDetails.getUsername());
        List<ChatMessage> messages = adminService.getUnfoundMessages();
        log.info("Found {} unfound messages", messages.size());
        return ResponseEntity.ok(messages);
    }

    @GetMapping("/feedback")
    public ResponseEntity<List<ChatMessage>> getFeedbackMessages(
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Fetching feedback messages for user: {}", userDetails.getUsername());
        List<ChatMessage> messages = adminService.getFeedbackMessages();
        log.info("Found {} feedback messages", messages.size());
        return ResponseEntity.ok(messages);
    }

    @GetMapping("/history")
    public ResponseEntity<?> getChatHistory(
            @AuthenticationPrincipal UserDetails userDetails) {
        // ... existing logic ...
        return ResponseEntity.ok(adminService.getLast100Messages());
    }

    @GetMapping("/sessions")
    public ResponseEntity<List<ChatSession>> getAllSessions(
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Fetching all chat sessions for admin: {}", userDetails.getUsername());
        boolean isDev = userDetails.getAuthorities().stream()
                .anyMatch(a -> a.getAuthority().equals("ROLE_DEV"));
        if (!isDev) {
            return ResponseEntity.status(403).build();
        }
        return ResponseEntity.ok(adminService.getAllSessions());
    }

    @GetMapping("/sessions/{sessionId}/messages")
    public ResponseEntity<List<ChatMessage>> getSessionMessages(
            @PathVariable String sessionId,
            @AuthenticationPrincipal UserDetails userDetails) {
        log.info("Fetching messages for session {} for admin: {}", sessionId, userDetails.getUsername());
        boolean isDev = userDetails.getAuthorities().stream()
                .anyMatch(a -> a.getAuthority().equals("ROLE_DEV"));
        if (!isDev) {
            return ResponseEntity.status(403).build();
        }
        return ResponseEntity.ok(adminService.getSessionMessages(sessionId));
    }
}
