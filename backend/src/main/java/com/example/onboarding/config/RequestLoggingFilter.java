package com.example.onboarding.config;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.UUID;

/**
 * Request logging filter for observability.
 *
 * Logs every HTTP request with:
 * - Unique Request ID (X-Request-ID header)
 * - Authenticated user email
 * - Method, path, status code, duration
 * - Structured fields via MDC for JSON logging
 *
 * Runs as a servlet filter (before Spring Security) to capture ALL requests.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public class RequestLoggingFilter extends OncePerRequestFilter {

    private static final Logger log = LoggerFactory.getLogger(RequestLoggingFilter.class);

    @Override
    protected void doFilterInternal(
            HttpServletRequest request,
            HttpServletResponse response,
            FilterChain filterChain) throws ServletException, IOException {

        // Skip actuator and health endpoints from verbose logging
        String path = request.getRequestURI();
        if (path.startsWith("/actuator") || path.equals("/health")) {
            filterChain.doFilter(request, response);
            return;
        }

        // Generate or reuse correlation ID
        String requestId = request.getHeader("X-Request-ID");
        if (requestId == null || requestId.isBlank()) {
            requestId = UUID.randomUUID().toString().substring(0, 8);
        }

        // Set MDC for structured logging
        MDC.put("requestId", requestId);
        MDC.put("method", request.getMethod());
        MDC.put("path", path);

        long startTime = System.currentTimeMillis();

        try {
            // Log request start
            log.info("→ {} {}", request.getMethod(), path);

            // Execute the request chain
            filterChain.doFilter(request, response);

            long duration = System.currentTimeMillis() - startTime;
            int status = response.getStatus();

            // Capture authenticated user
            String user = "-";
            Authentication auth = SecurityContextHolder.getContext().getAuthentication();
            if (auth != null && auth.isAuthenticated() && !"anonymousUser".equals(auth.getName())) {
                user = auth.getName();
            }

            MDC.put("user", user);
            MDC.put("duration_ms", String.valueOf(duration));
            MDC.put("status", String.valueOf(status));

            // Log response with appropriate level
            if (status >= 500) {
                log.error("← {} {} → {} ({}ms) user={}", request.getMethod(), path, status, duration, user);
            } else if (status >= 400) {
                log.warn("← {} {} → {} ({}ms) user={}", request.getMethod(), path, status, duration, user);
            } else {
                log.info("← {} {} → {} ({}ms) user={}", request.getMethod(), path, status, duration, user);
            }

            // Add observability headers to response
            response.setHeader("X-Request-ID", requestId);
            response.setHeader("X-Response-Time-Ms", String.valueOf(duration));

        } catch (Exception e) {
            long duration = System.currentTimeMillis() - startTime;
            MDC.put("duration_ms", String.valueOf(duration));
            MDC.put("status", "500");
            log.error("← {} {} → 500 ({}ms) ERROR: {}", request.getMethod(), path, duration, e.getMessage(), e);
            throw e;
        } finally {
            MDC.clear();
        }
    }
}
