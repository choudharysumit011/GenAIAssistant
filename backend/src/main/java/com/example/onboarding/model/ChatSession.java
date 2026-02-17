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
@Document(collection = "chat_sessions")
public class ChatSession {

    @Id
    private String id;

    @DBRef
    private User user;

    private String title;

    private LocalDateTime createdAt;

    private LocalDateTime updatedAt;

    @Builder.Default
    private java.util.List<String> unfoundQueries = new java.util.ArrayList<>();

    public java.util.List<String> getUnfoundQueries() {
        if (this.unfoundQueries == null) {
            this.unfoundQueries = new java.util.ArrayList<>();
        }
        return this.unfoundQueries;
    }
}
