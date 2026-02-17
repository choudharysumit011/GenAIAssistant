package com.example.onboarding.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class AiChatResponseDto {
    private String answer;
    private List<String> citations;
    private boolean unfound;

    @JsonProperty("is_shortcut")
    private boolean isShortcut;

    private String intent;

    @JsonProperty("missing_info")
    private String missingInfo;
}
