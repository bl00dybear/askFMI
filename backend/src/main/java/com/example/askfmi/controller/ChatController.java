package com.example.askfmi.controller;

import com.example.askfmi.dto.ConversationResponse;
import com.example.askfmi.service.ChatService;
import com.example.askfmi.util.AuthUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/chat")
public class ChatController {

    @Autowired
    private ChatService chatService;

    @GetMapping("/history")
    public ResponseEntity<?> GetChatHistory() {
        Long userId = AuthUtil.getCurrentUserId();

        List<ConversationResponse> conversations = chatService.getUserConversations(userId);
        Map<String, Object> response = new HashMap<>();
        response.put("conversations", conversations != null ? conversations : new ArrayList<>());
        response.put("totalConversations", conversations != null ? conversations.size() : 0);
        return ResponseEntity.ok(response);
    }
}
