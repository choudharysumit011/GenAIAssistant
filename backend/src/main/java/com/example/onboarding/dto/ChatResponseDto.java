package com.example.onboarding.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ChatResponseDto {
    private String sessionId;
    private String messageId;
    private String answer;
    private List<String> citations;
    private boolean unfound;
    private boolean isShortcut;
    private String intent;
}
