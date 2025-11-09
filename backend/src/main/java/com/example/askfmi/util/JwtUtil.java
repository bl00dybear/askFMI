package com.example.askfmi.util;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.util.Base64;

@Component
public class JwtUtil {

    @Value("${jwt.secret}")
    private String jwtSecret;

    @Value("${jwt.expiration}")
    private long jwtExpirationMs;

    public String generateToken(String email) {
        // Create a simple token format: email:timestamp:signature
        long expirationTime = System.currentTimeMillis() + jwtExpirationMs;
        String payload = email + ":" + expirationTime;
        String signature = createSignature(payload);
        return Base64.getEncoder().encodeToString((payload + ":" + signature).getBytes());
    }

    public String getEmailFromToken(String token) {
        try {
            String decoded = new String(Base64.getDecoder().decode(token));
            String[] parts = decoded.split(":");
            if (parts.length >= 3) {
                return parts[0];
            }
            throw new RuntimeException("Invalid token format");
        } catch (Exception e) {
            throw new RuntimeException("Invalid JWT token", e);
        }
    }

    public boolean validateToken(String token) {
        try {
            String decoded = new String(Base64.getDecoder().decode(token));
            String[] parts = decoded.split(":");
            if (parts.length != 3) {
                return false;
            }
            
            String email = parts[0];
            long expirationTime = Long.parseLong(parts[1]);
            String signature = parts[2];
            
            // Check expiration
            if (System.currentTimeMillis() > expirationTime) {
                return false;
            }
            
            // Verify signature
            String payload = email + ":" + expirationTime;
            String expectedSignature = createSignature(payload);
            return signature.equals(expectedSignature);
            
        } catch (Exception e) {
            return false;
        }
    }

    private String createSignature(String payload) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            SecretKeySpec secretKey = new SecretKeySpec(jwtSecret.getBytes(StandardCharsets.UTF_8), "HmacSHA256");
            mac.init(secretKey);
            byte[] signatureBytes = mac.doFinal(payload.getBytes(StandardCharsets.UTF_8));
            return Base64.getEncoder().encodeToString(signatureBytes);
        } catch (Exception e) {
            throw new RuntimeException("Error creating signature", e);
        }
    }
}