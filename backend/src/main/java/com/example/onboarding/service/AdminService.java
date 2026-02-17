package com.example.onboarding.service;

import com.example.onboarding.model.ChatMessage;
import com.example.onboarding.model.ChatSession;
import com.example.onboarding.repository.ChatMessageRepository;
import com.example.onboarding.repository.ChatSessionRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;

@Service
@RequiredArgsConstructor
public class AdminService {

    private final ChatMessageRepository chatMessageRepository;
    private final ChatSessionRepository chatSessionRepository;
    private final RestTemplate restTemplate = new RestTemplate();

    @Value("${ai.service.url:http://localhost:8000}")
    private String aiServiceUrl;

    public void ingestKnowledge(MultipartFile file) throws IOException {
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.MULTIPART_FORM_DATA);

        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        body.add("file", new ByteArrayResource(file.getBytes()) {
            @Override
            public String getFilename() {
                return file.getOriginalFilename();
            }
        });

        HttpEntity<MultiValueMap<String, Object>> requestEntity = new HttpEntity<>(body, headers);

        restTemplate.postForEntity(aiServiceUrl + "/ingest_knowledge", requestEntity, String.class);
    }

    public void ingestWeb(String url) {
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        com.example.onboarding.dto.WebIngestRequest request = new com.example.onboarding.dto.WebIngestRequest();
        request.setUrl(url);

        HttpEntity<com.example.onboarding.dto.WebIngestRequest> requestEntity = new HttpEntity<>(request, headers);
        restTemplate.postForEntity(aiServiceUrl + "/ingest_web", requestEntity, String.class);
    }

    public void ingestApi(String url, String method, java.util.Map<String, String> headers,
            java.util.Map<String, Object> body) {
        HttpHeaders httpHeaders = new HttpHeaders();
        httpHeaders.setContentType(MediaType.APPLICATION_JSON);

        com.example.onboarding.dto.ApiIngestRequest request = new com.example.onboarding.dto.ApiIngestRequest();
        request.setUrl(url);
        request.setMethod(method);
        request.setHeaders(headers);
        request.setBody(body);

        HttpEntity<com.example.onboarding.dto.ApiIngestRequest> requestEntity = new HttpEntity<>(request, httpHeaders);
        restTemplate.postForEntity(aiServiceUrl + "/ingest_api", requestEntity, String.class);
    }

    public List<ChatMessage> getUnfoundMessages() {
        return chatMessageRepository.findByIsUnfoundTrue();
    }

    public List<ChatMessage> getFeedbackMessages() {
        return chatMessageRepository.findByFeedbackNotNull();
    }

    public List<ChatMessage> getLast100Messages() {
        return chatMessageRepository.findTop100ByOrderByTimestampDesc();
    }

    public List<ChatSession> getAllSessions() {
        return chatSessionRepository.findAllByOrderByUpdatedAtDesc();
    }

    public List<ChatMessage> getSessionMessages(String sessionId) {
        ChatSession session = chatSessionRepository.findById(sessionId)
                .orElseThrow(() -> new RuntimeException("Session not found"));
        return chatMessageRepository.findBySessionOrderByTimestampAsc(session);
    }
}
