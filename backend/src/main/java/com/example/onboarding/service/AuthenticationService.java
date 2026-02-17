package com.example.onboarding.service;

import com.example.onboarding.dto.AuthenticationRequest;
import com.example.onboarding.dto.AuthenticationResponse;
import com.example.onboarding.dto.RegisterRequest;
import com.example.onboarding.model.Role;
import com.example.onboarding.model.User;
import com.example.onboarding.repository.UserRepository;
import com.example.onboarding.security.JwtService;
import lombok.RequiredArgsConstructor;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class AuthenticationService {
        private final UserRepository repository;
        private final PasswordEncoder passwordEncoder;
        private final JwtService jwtService;
        private final AuthenticationManager authenticationManager;
        private final EmailService emailService;

        public AuthenticationResponse register(RegisterRequest request) {
                var existingUser = repository.findByUsername(request.getUsername());
                if (existingUser.isPresent()) {
                        if (existingUser.get().isVerified()) {
                                throw new RuntimeException("User already exists");
                        } else {
                                // Resend OTP to unverified user
                                String otp = generateOtp();
                                var user = existingUser.get();
                                user.setPassword(passwordEncoder.encode(request.getPassword()));
                                user.setRole(request.getRole() != null ? request.getRole() : Role.USER);
                                user.setTeamName(request.getTeamName());
                                user.setName(request.getName());
                                user.setOtp(otp);
                                user.setOtpExpiry(java.time.LocalDateTime.now().plusMinutes(10));
                                repository.save(user);

                                emailService.sendOtpEmail(user.getUsername(), otp);
                                return AuthenticationResponse.builder()
                                                .username(user.getUsername())
                                                .message("User already exists but not verified. New OTP sent.")
                                                .build();
                        }
                }

                String otp = generateOtp();
                var user = User.builder()
                                .username(request.getUsername())
                                .password(passwordEncoder.encode(request.getPassword()))
                                .role(request.getRole() != null ? request.getRole() : Role.USER)
                                .teamName(request.getTeamName())
                                .name(request.getName())
                                .isVerified(false)
                                .otp(otp)
                                .otpExpiry(java.time.LocalDateTime.now().plusMinutes(10))
                                .build();
                repository.save(user);

                emailService.sendOtpEmail(user.getUsername(), otp);

                // We don't return a token here anymore, user must verify first
                return AuthenticationResponse.builder()
                                .username(user.getUsername())
                                .message("Registration successful. Please check your email for OTP.")
                                .build();
        }

        public AuthenticationResponse verifyOtp(String username, String otp) {
                System.out.println("Verifying OTP for user: " + username);
                var user = repository.findByUsername(username)
                                .orElseThrow(() -> new RuntimeException("User not found"));

                System.out.println("Stored OTP: " + user.getOtp());
                System.out.println("Received OTP: " + otp);
                System.out.println("OTP Expiry: " + user.getOtpExpiry());
                System.out.println("Current Time: " + java.time.LocalDateTime.now());

                if (user.getOtp() == null || !user.getOtp().trim().equals(otp.trim())) {
                        System.out.println("OTP mismatch or null");
                        throw new RuntimeException("Invalid OTP");
                }

                if (user.getOtpExpiry().isBefore(java.time.LocalDateTime.now())) {
                        System.out.println("OTP expired");
                        throw new RuntimeException("OTP expired");
                }

                user.setVerified(true);
                user.setOtp(null);
                user.setOtpExpiry(null);
                repository.save(user);
                System.out.println("User verified successfully");

                var jwtToken = jwtService.generateToken(new org.springframework.security.core.userdetails.User(
                                user.getUsername(),
                                user.getPassword(),
                                java.util.Collections
                                                .singletonList(new org.springframework.security.core.authority.SimpleGrantedAuthority(
                                                                "ROLE_" + user.getRole().name()))));
                return AuthenticationResponse.builder()
                                .token(jwtToken)
                                .role(user.getRole())
                                .username(user.getUsername())
                                .build();
        }

        public AuthenticationResponse authenticate(AuthenticationRequest request) {
                var user = repository.findByUsername(request.getUsername())
                                .orElseThrow(() -> new RuntimeException("User not found"));

                if (!user.isVerified()) {
                        throw new RuntimeException("Account not verified. Please verify your email.");
                }

                authenticationManager.authenticate(
                                new UsernamePasswordAuthenticationToken(
                                                request.getUsername(),
                                                request.getPassword()));

                var jwtToken = jwtService.generateToken(new org.springframework.security.core.userdetails.User(
                                user.getUsername(),
                                user.getPassword(),
                                java.util.Collections
                                                .singletonList(new org.springframework.security.core.authority.SimpleGrantedAuthority(
                                                                "ROLE_" + user.getRole().name()))));
                return AuthenticationResponse.builder()
                                .token(jwtToken)
                                .role(user.getRole())
                                .username(user.getUsername())
                                .build();
        }

        public void forgotPassword(String email) {
                var user = repository.findByUsername(email)
                                .orElseThrow(() -> new RuntimeException("User not found"));

                String otp = generateOtp();
                user.setOtp(otp);
                user.setOtpExpiry(java.time.LocalDateTime.now().plusMinutes(10));
                repository.save(user);

                emailService.sendOtpEmail(email, otp);
        }

        public void resetPassword(String email, String otp, String newPassword) {
                var user = repository.findByUsername(email)
                                .orElseThrow(() -> new RuntimeException("User not found"));

                if (user.getOtp() == null || !user.getOtp().equals(otp)) {
                        throw new RuntimeException("Invalid OTP");
                }

                if (user.getOtpExpiry().isBefore(java.time.LocalDateTime.now())) {
                        throw new RuntimeException("OTP expired");
                }

                user.setPassword(passwordEncoder.encode(newPassword));
                user.setOtp(null);
                user.setOtpExpiry(null);
                repository.save(user);
        }

        public void changePassword(String username, String currentPassword, String newPassword) {
                var user = repository.findByUsername(username)
                                .orElseThrow(() -> new RuntimeException("User not found"));

                if (!passwordEncoder.matches(currentPassword, user.getPassword())) {
                        throw new RuntimeException("Invalid current password");
                }

                user.setPassword(passwordEncoder.encode(newPassword));
                repository.save(user);
        }

        public AuthenticationResponse getCurrentUser(String username) {
                var user = repository.findByUsername(username)
                                .orElseThrow(() -> new RuntimeException("User not found"));
                return AuthenticationResponse.builder()
                                .username(user.getUsername())
                                .role(user.getRole())
                                .name(user.getName())
                                .teamName(user.getTeamName())
                                .build();
        }

        private String generateOtp() {
                return String.format("%06d", new java.util.Random().nextInt(999999));
        }
}
