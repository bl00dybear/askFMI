package com.example.askfmi.service;

import com.example.askfmi.dto.ConversationResponse;
import com.example.askfmi.entity.Conversation;
import com.example.askfmi.repository.ConversationRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class ChatService {

    @Autowired
    private ConversationRepository conversationRepository;

    public List<ConversationResponse> getUserConversations(Long userId) {
        var conversations = conversationRepository.findByUserIdOrderByUpdatedAtDesc(userId);
        return conversations.stream()
                .map(this::conversationToResponse)
                .toList();
    }

    private ConversationResponse conversationToResponse(Conversation conversation) {
        return new ConversationResponse(
                conversation.getId(),
                conversation.getTitle(),
                conversation.getCreatedAt(),
                conversation.getUpdatedAt()
        );
    }
}
