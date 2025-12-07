import React, { useState } from "react";
import { agentClient, bookDocs } from "../agent/agentConfig";

export default function ChatWidget() {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");

  const sendMessage = async () => {
    if (!input) return;

    const userMessage = { sender: "user", text: input };
    setMessages([...messages, userMessage]);
    setInput("");

    // Get the current page path for page-aware answers
    const currentPage = window.location.pathname;

    const resolvedBookDocs = await bookDocs;
    // Auto RAG + page context
    const prompt =
      `User is reading page: ${currentPage}\n\n` +
      resolvedBookDocs.map(d => `${d.title}: ${d.content}`).join("\n") +
      `\nUser: ${input}`;

    try {
      const response = await agentClient.chat.completions.create({
        model: "gpt-4o-mini",
        messages: [{ role: "user", content: prompt }],
      });

      const agentMessage = {
        sender: "agent",
        text: response.choices[0].message.content,
      };

      setMessages(prev => [...prev, agentMessage]);
    } catch (error) {
      console.error("Agent error:", error);
      const errorMessage = { sender: "agent", text: "Sorry, something went wrong." };
      setMessages(prev => [...prev, errorMessage]);
    }
  };

  return (
    <>
      {/* Floating button */}
      <button
        onClick={() => setOpen(!open)}
        className="fixed bottom-6 right-6 bg-[#FF00A8] text-white p-4 rounded-full shadow-lg hover:scale-110 transition-transform"
      >
        💬
      </button>

      {/* Chat window */}
      {open && (
        <div className="fixed bottom-20 right-6 w-80 h-96 bg-[#0A0F1D] text-white rounded-xl shadow-xl flex flex-col">
          <div className="flex-1 p-4 overflow-y-auto">
            {messages.map((m, i) => (
              <div key={i} className={m.sender === "user" ? "text-right" : "text-left"}>
                <span
                  className={
                    m.sender === "user"
                      ? "bg-[#FF00A8] px-2 py-1 rounded inline-block"
                      : "bg-[#1A76FF] px-2 py-1 rounded inline-block"
                  }
                >
                  {m.text}
                </span>
              </div>
            ))}
          </div>
          <div className="p-2 flex">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              className="flex-1 p-2 rounded text-black"
              placeholder="Ask about the book..."
            />
            <button
              onClick={sendMessage}
              className="ml-2 bg-[#FF00A8] p-2 rounded hover:scale-105 transition-transform"
            >
              Send
            </button>
          </div>
        </div>
      )}
    </>
  );
}
