package com.example.onboarding.dto;

import lombok.Data;
import java.util.Map;

@Data
public class ApiIngestRequest {
    private String url;
    private String method;
    private Map<String, String> headers;
    private Map<String, Object> body;
}
