<script lang="ts">
    import { engramStore } from '../../stores/engramStore';

    let topic = "";
    let messages = [];
    let input = "";
    let isLoading = false;
    let isSaving = false;
    let sessionActive = false;

    // Start the interview session
    async function startSession() {
        if (!topic.trim()) return;
        sessionActive = true;
        messages = [];
        
        // Initial system prompt to set the persona
        const systemPrompt = `You are an expert interviewer. Your goal is to help the user generate high-quality memories about the topic: "${topic}". Ask insightful questions one by one. Do not be repetitive.`;
        
        // Trigger first question
        await sendMessage(systemPrompt, "Hello. I'm ready to discuss " + topic + ".");
    }

    async function sendMessage(sysPrompt = null, userMsg = input) {
        if (!userMsg.trim() && !sysPrompt) return;
        
        messages = [...messages, { role: 'user', content: userMsg }];
        input = "";
        isLoading = true;

        try {
            const body = { 
                message: userMsg,
                system_prompt: sysPrompt || `You are an interviewer focusing on: ${topic}. Ask the next question.`
            };

            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body)
            });

            if (response.ok) {
                const data = await response.json();
                messages = [...messages, { role: 'assistant', content: data.response }];
            } else {
                const text = await response.text();
                let errMsg;
                try {
                    errMsg = JSON.parse(text).detail;
                } catch {
                    errMsg = `Server Error (${response.status})`;
                }
                messages = [...messages, { role: 'system', content: `Error: ${errMsg}` }];
            }
        } catch (e) {
            console.error(e);
            messages = [...messages, { role: 'system', content: 'Connection failure.' }];
        } finally {
            isLoading = false;
        }
    }

    async function saveSession() {
        if (messages.length === 0) return;
        isSaving = true;

        // Format transcript
        const content = messages.map(m => `${m.role === 'user' ? 'User' : 'Assistant'}: ${m.content}`).join('\n\n');
        
        try {
            const res = await fetch('/api/ingest_text', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    content,
                    filename: `interview_${topic.replace(/\s+/g, '_')}_${Date.now()}.txt`
                })
            });
            
            if (res.ok) {
                alert('Session saved to memory stream!');
                sessionActive = false;
                messages = [];
                topic = "";
            } else {
                alert('Failed to save session.');
            }
        } catch (e) {
            console.error(e);
            alert('Error saving session.');
        } finally {
            isSaving = false;
        }
    }
</script>

<div class="space-y-6">
    <h2 class="h2">Data Generation Studio</h2>
    
    {#if !sessionActive}
        <div class="card p-6 space-y-4">
            <h3 class="h3">Start New Interview</h3>
            <p>Define a topic, and the system will interview you to extract memories.</p>
            <input class="input" type="text" placeholder="Topic (e.g., My Philosophy on AI, Early Childhood, Coding Style)" bind:value={topic} />
            <button class="btn variant-filled-primary" disabled={!topic} on:click={startSession}>
                Begin Interview
            </button>
        </div>
    {:else}
        <div class="card p-4 space-y-4 max-h-[60vh] overflow-y-auto">
            {#each messages as msg}
                <div class="p-2 rounded-lg {msg.role === 'user' ? 'bg-surface-700 ml-8' : 'bg-surface-600 mr-8'}">
                    <strong>{msg.role === 'user' ? 'You' : 'Interviewer'}:</strong>
                    <p class="whitespace-pre-wrap">{msg.content}</p>
                </div>
            {/each}
            {#if isLoading}
                <div class="animate-pulse">Thinking...</div>
            {/if}
        </div>

        <div class="flex gap-2">
            <textarea class="textarea" rows="2" placeholder="Answer here..." bind:value={input}></textarea>
            <button class="btn variant-filled-secondary" disabled={isLoading} on:click={() => sendMessage()}>Reply</button>
        </div>

        <div class="flex justify-end pt-4 border-t border-surface-500">
            <button class="btn variant-filled-success" disabled={isSaving || isLoading} on:click={saveSession}>
                {isSaving ? 'Saving...' : 'Finish & Save to Memory'}
            </button>
        </div>
    {/if}
</div>
