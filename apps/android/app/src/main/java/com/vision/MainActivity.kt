package com.vision
// Scaffold: wire Compose UI to BrainClient (health + chat completions).
class BrainClient(private val base: String = "http://10.0.2.2:8000") {
    fun healthUrl() = "$base/health"
    fun chatUrl() = "$base/v1/chat/completions"
}
