import { useState, useRef } from 'react'
import ChatContainer from './components/ChatContainer'
import ChatInput from './components/ChatInput'

function App() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [isGenerating, setIsGenerating] = useState(false)
  const abortControllerRef = useRef(null)

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    if (!input.trim() || isGenerating) return;

    const userMessage = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setIsGenerating(true);

    // Backend streaming response
    setMessages(prev => [...prev, { role: 'assistant', content: '' }]);
    
    abortControllerRef.current = new AbortController();
    const signal = abortControllerRef.current.signal;
    
    // The request messages must include the new user message
    const currentMessages = [...messages, { role: 'user', content: userMessage }];

    try {
      const response = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: currentMessages }),
        signal
      });

      if (!response.ok) {
        throw new Error('Failed to connect to the backend.');
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      
      let currentContent = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        
        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const dataStr = line.slice(6);
            if (dataStr.trim() === '[DONE]') {
              continue;
            }
            try {
              const data = JSON.parse(dataStr);
              if (data.error) {
                console.error("Backend error:", data.error);
                currentContent += "\n\n**Error**: " + data.error;
              } else if (data.content) {
                currentContent += data.content;
              }
              
              setMessages(prev => {
                const newMessages = [...prev];
                const lastIdx = newMessages.length - 1;
                newMessages[lastIdx] = { ...newMessages[lastIdx], content: currentContent };
                return newMessages;
              });
            } catch (e) {
              // Ignore incomplete JSON chunks when split across stream boundary
            }
          }
        }
      }
    } catch (err) {
      if (err.name === 'AbortError') {
        console.log('Stream aborted');
      } else {
        console.error('Error fetching chat:', err);
        setMessages(prev => {
          const newMessages = [...prev];
          newMessages[newMessages.length - 1].content += "\n\n*Error: Could not reach the backend.*";
          return newMessages;
        });
      }
    } finally {
      setIsGenerating(false);
      abortControllerRef.current = null;
    }
  }

  const handleStop = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      setIsGenerating(false);
    }
  }

  return (
    <div className="flex flex-col h-[100dvh] w-full bg-[#FAFAFA] font-sans">
      <header className="absolute top-0 w-full h-14 flex items-center px-4 md:px-6 z-10 bg-transparent">
        <h1 className="text-lg font-semibold tracking-tight text-zinc-900 hidden sm:block">PKOS</h1>
      </header>
      
      <ChatContainer messages={messages} isGenerating={isGenerating} />
      
      <div className="flex-shrink-0 bg-gradient-to-t from-[#FAFAFA] via-[#FAFAFA] to-transparent pt-4 pb-2 z-10">
        <ChatInput 
          input={input} 
          setInput={setInput} 
          onSubmit={handleSubmit} 
          isGenerating={isGenerating} 
          onStop={handleStop} 
        />
      </div>
    </div>
  )
}

export default App
