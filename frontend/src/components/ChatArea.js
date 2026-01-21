import React, { useState } from 'react';

function ChatArea() {
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState('');

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!input.trim()) return;

        // add user message to local state
        setMessages([...messages, { role: 'user', content: input }]);
        setInput('');

        // placeholder response - in production this would call ai backend api
        setTimeout(() => {
            setMessages((prev) => [
                ...prev,
                { role: 'assistant', content: 'This is a placeholder response. AI integration coming soon!' },
            ]);
        }, 500);
    };

    return (
        <div className="chat-area">
            <div className="chat-messages">
                {messages.length === 0 ? (
                    // welcome screen shown when no messages exist
                    <div className="welcome-screen">
                        <h1>askFMI</h1>
                        <p>How can I help you today?</p>
                    </div>
                ) : (
                    // render all messages in chronological order
                    messages.map((msg, index) => (
                        <div key={index} className={`message ${msg.role}`}>
                            <div className="message-content">{msg.content}</div>
                        </div>
                    ))
                )}
            </div>

            <div className="chat-input-container">
                <form onSubmit={handleSubmit} className="chat-form">
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Message askFMI..."
                        className="chat-input"
                    />
                    <button type="submit" className="send-btn">
                        Send
                    </button>
                </form>
            </div>
        </div>
    );
}

export default ChatArea;
