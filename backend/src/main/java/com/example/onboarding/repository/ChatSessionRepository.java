package com.example.onboarding.repository;

import com.example.onboarding.model.ChatSession;
import com.example.onboarding.model.User;
import org.springframework.data.mongodb.repository.MongoRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface ChatSessionRepository extends MongoRepository<ChatSession, String> {
    List<ChatSession> findByUserOrderByUpdatedAtDesc(User user);

    List<ChatSession> findAllByOrderByUpdatedAtDesc();
}
