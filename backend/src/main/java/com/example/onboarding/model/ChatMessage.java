package com.example.onboarding.model;

import java.time.LocalDateTime;

import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.DBRef;
import org.springframework.data.mongodb.core.mapping.Document;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@Document(collection = "chat_messages")
public class ChatMessage {

    @Id
    private String id;

    @DBRef
    private ChatSession session;

    private String role; // "user" or "assistant"

    private String content;

    private LocalDateTime timestamp;

    private Feedback feedback;

    private boolean isUnfound;

    private String missingInfo;

    private String userQuery;

    @Builder.Default
    private boolean isShortcut = false;

    private String detectedIntent;
}
