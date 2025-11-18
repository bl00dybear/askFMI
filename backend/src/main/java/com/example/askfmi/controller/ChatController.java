package com.example.askfmi.controller;

import com.example.askfmi.util.AuthUtil;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/chat")
public class ChatController {

    @GetMapping("/history")
    public ResponseEntity<?> GetChatHistory() {
        Long userId = AuthUtil.getCurrentUserId();

        // for now let s just return an empty array and the current user id
        Map<String, Object> response = new HashMap<>();
        response.put("userId", userId);
        response.put("chatHistory", new ArrayList<>());
        return ResponseEntity.ok(response);
    }
}
