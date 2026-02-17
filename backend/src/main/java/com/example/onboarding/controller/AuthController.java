package com.example.onboarding.controller;

import com.example.onboarding.dto.AuthenticationRequest;
import com.example.onboarding.dto.AuthenticationResponse;
import com.example.onboarding.dto.RegisterRequest;
import com.example.onboarding.service.AuthenticationService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/auth")
@RequiredArgsConstructor
public class AuthController {

    private final AuthenticationService service;

    @PostMapping("/register")
    public ResponseEntity<AuthenticationResponse> register(
            @RequestBody RegisterRequest request) {
        return ResponseEntity.ok(service.register(request));
    }

    @PostMapping("/verify-otp")
    public ResponseEntity<AuthenticationResponse> verifyOtp(
            @RequestBody java.util.Map<String, String> request) {
        System.out.println("AuthController: verifyOtp called with " + request);
        return ResponseEntity.ok(service.verifyOtp(request.get("username"), request.get("otp")));
    }

    @PostMapping("/login")
    public ResponseEntity<AuthenticationResponse> authenticate(
            @RequestBody AuthenticationRequest request) {
        return ResponseEntity.ok(service.authenticate(request));
    }

    @PostMapping("/forgot-password")
    public ResponseEntity<?> forgotPassword(
            @RequestBody java.util.Map<String, String> request) {
        service.forgotPassword(request.get("email"));
        return ResponseEntity.ok("OTP sent to email");
    }

    @PostMapping("/reset-password")
    public ResponseEntity<?> resetPassword(
            @RequestBody java.util.Map<String, String> request) {
        service.resetPassword(request.get("email"), request.get("otp"), request.get("newPassword"));
        return ResponseEntity.ok("Password reset successfully");
    }

    @org.springframework.web.bind.annotation.GetMapping("/me")
    public ResponseEntity<AuthenticationResponse> getCurrentUser(
            @org.springframework.security.core.annotation.AuthenticationPrincipal org.springframework.security.core.userdetails.UserDetails userDetails) {
        // We can reuse AuthenticationResponse to return user details
        // Or create a new DTO. Reusing for simplicity as it has username and role.
        // We might need to fetch the full user entity if we want more details like Name
        // and Team.
        // For now, let's fetch the user to get all details.
        // Ideally, we should have a separate UserProfileDto.
        // Let's assume the service can help or we fetch from repository.
        // Since service doesn't have a getUser method exposed, let's rely on what we
        // have or add one.
        // Actually, let's just return what we have in UserDetails for now, or better,
        // fetch from DB.
        // But wait, AuthenticationResponse has username, role, token.
        // Let's create a simple map for now to return all details including name and
        // team.
        return ResponseEntity.ok(service.getCurrentUser(userDetails.getUsername()));
    }

    @PostMapping("/change-password")
    public ResponseEntity<?> changePassword(
            @RequestBody java.util.Map<String, String> request,
            @org.springframework.security.core.annotation.AuthenticationPrincipal org.springframework.security.core.userdetails.UserDetails userDetails) {
        service.changePassword(userDetails.getUsername(), request.get("currentPassword"), request.get("newPassword"));
        return ResponseEntity.ok("Password changed successfully");
    }
}
