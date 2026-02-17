
package com.example.onboarding.repository;

import com.example.onboarding.model.ChatMessage;
import com.example.onboarding.model.ChatSession;
import org.springframework.data.mongodb.repository.MongoRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface ChatMessageRepository extends MongoRepository<ChatMessage, String> {
    List<ChatMessage> findBySessionOrderByTimestampAsc(ChatSession session);

    List<ChatMessage> findByIsUnfoundTrue();

    @org.springframework.data.mongodb.repository.Query("{ 'feedback': { $ne: null } }")
    List<ChatMessage> findByFeedbackNotNull();

    List<ChatMessage> findBySessionInAndFeedbackNotNull(List<ChatSession> sessions);

    List<ChatMessage> findTop100ByOrderByTimestampDesc();
}
