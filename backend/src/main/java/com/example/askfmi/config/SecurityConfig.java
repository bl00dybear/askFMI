package com.example.askfmi.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.web.SecurityFilterChain;

@Configuration
public class SecurityConfig {

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
        http
//            .csrf().disable() // Disable CSRF for simplicity
            // don t need auth for /ping
            .authorizeHttpRequests((auth ) -> auth
                .requestMatchers("/ping").permitAll()
                .anyRequest().authenticated()
            );
        return http.build();
    }
}
