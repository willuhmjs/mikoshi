<script lang="ts">
	import { engramStore } from '../../stores/engramStore';
    import { onMount, afterUpdate } from 'svelte';

    // Types
    type Message = {
        role: 'user' | 'assistant' | 'system';
        content: string;
    };

	let messages: Message[] = [
		{ role: 'assistant', content: 'Link established. I am ready to access the memory stream.' }
	];
    
	let input = "";
	let isLoading = false;
    let elemChat: HTMLElement;

    function scrollChatBottom() {
        setTimeout(() => {
            if (elemChat) {
                elemChat.scrollTop = elemChat.scrollHeight;
            }
        }, 0);
    }

	async function sendMessage() {
		if (!input.trim() || isLoading) return;
        
        const userMsg = input;
        input = ""; // Clear input immediately
        
        // Add user message
        messages = [...messages, { role: 'user', content: userMsg }];
        scrollChatBottom();
        
        isLoading = true;

		try {
			const response = await fetch('/api/chat', {
				method: 'POST',
		              headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ message: userMsg })
			});

			if (response.ok) {
				const result = await response.json();
			             messages = [...messages, { role: 'assistant', content: result.response }];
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
		} catch (error) {
			console.error('Error:', error);
			         messages = [...messages, { role: 'system', content: 'Connection failure.' }];
		} finally {
            isLoading = false;
            scrollChatBottom();
        }
	}

    function onKeyDown(e: KeyboardEvent) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    }
</script>

<div class="h-full flex flex-col space-y-4 max-h-[calc(100vh-120px)]">
    <div class="flex justify-between items-center">
        <h2 class="h2">Synapse Interlink</h2>
        <div class="badge variant-soft-primary">
            {$engramStore.activeEngramId ? `Engram: ${$engramStore.activeEngramId.substring(0,8)}...` : 'No Active Engram'}
        </div>
    </div>

    <!-- Chat Window -->
    <div class="card p-4 overflow-y-auto flex-grow space-y-4" bind:this={elemChat}>
        {#each messages as msg}
            <div class="flex flex-col space-y-1 {msg.role === 'user' ? 'items-end' : 'items-start'}">
                <div class="card p-3 rounded-xl max-w-[80%] 
                    {msg.role === 'user' ? 'variant-filled-primary rounded-tr-none' : 
                     msg.role === 'assistant' ? 'variant-filled-surface rounded-tl-none' : 'variant-soft-error'}">
                    <p class="whitespace-pre-wrap">{msg.content}</p>
                </div>
                <span class="text-xs opacity-50 uppercase">{msg.role}</span>
            </div>
        {/each}
        {#if isLoading}
            <div class="flex flex-col space-y-1 items-start">
                 <div class="card p-3 rounded-xl variant-soft-surface animate-pulse">
                    ...
                 </div>
            </div>
        {/if}
    </div>

    <!-- Input Area -->
    <div class="flex gap-2">
        <textarea
            class="textarea"
            rows="1"
            placeholder="Query the construct..."
            bind:value={input}
            on:keydown={onKeyDown}
            disabled={isLoading}
        />
        <button class="btn variant-filled-primary" on:click={sendMessage} disabled={isLoading}>
            Send
        </button>
    </div>
</div>
