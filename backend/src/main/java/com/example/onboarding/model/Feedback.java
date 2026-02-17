package com.example.onboarding.model;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class Feedback {
    private Rating rating;
    private String comment;

    public enum Rating {
        LIKE,
        DISLIKE
    }
}
