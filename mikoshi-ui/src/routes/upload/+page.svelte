<script lang="ts">
    import { onMount } from 'svelte';
	import { engramStore } from '../../stores/engramStore';
    import { ProgressBar } from '@skeletonlabs/skeleton';

	let files: FileList | null = null;
	let isDragging = false;
	   let uploadStatus = '';
	   let isUploading = false;
	   let trainingProgress = 0;
	   let uploadProgress = 0;

	   let engrams: any[] = [];
	   let memories: any[] = [];
	   let showMemories = false;

	   async function fetchEngrams() {
	       try {
	           const res = await fetch('/api/engrams');
	           if (res.ok) engrams = await res.json();
	       } catch (e) {
	           console.error("Failed to fetch engrams", e);
	       }
	   }

	   async function deleteEngram(id: string) {
	       if(!confirm('Delete this engram?')) return;
	       try {
	           const res = await fetch(`/api/engrams/${id}`, { method: 'DELETE' });
	           if (res.ok) {
	               fetchEngrams();
	           } else {
	               console.error('Failed to delete engram', await res.text());
	               alert('Failed to delete engram');
	           }
	       } catch (e) {
	           console.error("Failed to delete engram", e);
	           alert('Error deleting engram');
	       }
	   }

	   async function fetchMemories() {
	       try {
	           const res = await fetch('/api/memories');
	           if (res.ok) memories = await res.json();
	       } catch (e) {
	           console.error("Failed to fetch memories", e);
	       }
	   }

	   async function toggleMemories() {
	       showMemories = !showMemories;
	       if (showMemories) {
	           await fetchMemories();
	       }
	   }

	   async function deleteMemory(id: number) {
	       if(!confirm('Delete this memory entry?')) return;
	       try {
	           const res = await fetch(`/api/memories/${id}`, { method: 'DELETE' });
	           if (res.ok) {
	               memories = memories.filter(m => m.id !== id);
	           } else {
	               console.error('Failed to delete memory', await res.text());
	               alert('Failed to delete memory');
	           }
	       } catch (e) {
	           console.error("Failed to delete memory", e);
	           alert('Error deleting memory');
	       }
	   }

	   onMount(() => {
	       fetchEngrams();
	   });

	function handleDragOver(e: DragEvent) {
		e.preventDefault();
		isDragging = true;
	}

	function handleDragLeave() {
		isDragging = false;
	}

	function handleDrop(e: DragEvent) {
		e.preventDefault();
		isDragging = false;
		if (e.dataTransfer?.files) {
			files = e.dataTransfer.files;
            uploadStatus = 'Files selected. Ready to ingest.';
		}
	}

    function handleFileSelect(e: Event) {
        const target = e.target as HTMLInputElement;
        if (target.files) {
            files = target.files;
            uploadStatus = 'Files selected. Ready to ingest.';
        }
    }

    async function ingestFiles() {
        if (!files || files.length === 0) return;
        
        isUploading = true;
        uploadProgress = 0;
        uploadStatus = 'Ingesting files into Memory Stream...';
        
        try {
            for (let i = 0; i < files.length; i++) {
                const formData = new FormData();
                formData.append('file', files[i]);
                
                const res = await fetch('/api/upload', {
                    method: 'POST',
                    body: formData
                });
                
                if (!res.ok) {
                    const text = await res.text();
                    try {
                        const errData = JSON.parse(text);
                        throw new Error(errData.detail || `Failed to upload ${files[i].name}`);
                    } catch (parseError) {
                        throw new Error(`Server Error (${res.status}): ${text.substring(0, 50)}...`);
                    }
                }
                
                uploadProgress = ((i + 1) / files.length) * 100;
            }
            uploadStatus = 'Ingestion complete! Ready to train.';
        } catch (e) {
            console.error(e);
            uploadStatus = `Error: ${e.message}`;
        } finally {
            isUploading = false;
        }
    }

	async function trainEngram() {
		engramStore.setStatus('training');
	       uploadStatus = 'Initiating training...';
	       trainingProgress = 0;

		try {
			const response = await fetch('/api/train', {
				method: 'POST'
			});

			if (response.ok) {
				const result = await response.json();
	               const engramId = result.engram_id;
	               
	               // Start listening for progress
	               const eventSource = new EventSource(`/api/train/events/${engramId}`);
	               
	               eventSource.onmessage = (event) => {
	                   const data = JSON.parse(event.data);
	                   trainingProgress = data.progress;
	                   uploadStatus = data.message;
	                   
	                   if (data.status === 'completed') {
	                       eventSource.close();
	                       engramStore.setStatus('compiled');
	                       if (engramId) {
	                           engramStore.setActiveEngram(engramId);
	                       }
	                       uploadStatus = 'Training complete!';
	                       fetchEngrams(); // Refresh list
	                   } else if (data.status === 'failed') {
	                       eventSource.close();
	                       engramStore.setStatus('idle');
	                       uploadStatus = `Training failed: ${data.message}`;
	                   }
	               };
	               
	               eventSource.onerror = (e) => {
	                    // Check if it's just a closure
	                    if (engramStore.status !== 'training') return;
	                    console.error("SSE Error", e);
	               };

			} else {
				engramStore.setStatus('idle');
	               const err = await response.json();
	               uploadStatus = `Training failed: ${err.detail}`;
			}
		} catch (error) {
			engramStore.setStatus('idle');
	           uploadStatus = 'Error contacting backend.';
			console.error('Error:', error);
		}
	}
</script>

<div class="space-y-6">
	<h2 class="h2">Upload Deck</h2>

    <div class="alert variant-soft-secondary">
        <div class="alert-message">
            <h3 class="h3">Instructions</h3>
            <p>Upload data to build your Digital Twin (Engram).</p>
            <ul class="list-disc list-inside mt-2 space-y-1">
                <li><strong>Supported Formats:</strong> <code>.txt</code>, <code>.md</code>, <code>.pdf</code></li>
                <li><strong>For Knowledge (RAG):</strong> Upload raw documents, articles, or notes. The system will chunk and index them for retrieval.</li>
                <li><strong>For Personality (Training):</strong> Upload chat logs or interview transcripts. Format as <code>User: Message \n Assistant: Message</code> for best results.</li>
            </ul>
            <p class="mt-2 text-sm opacity-75"><strong>Workflow:</strong> 1. Ingest (Index Data) &rarr; 2. Train (Fine-tune Model)</p>
        </div>
    </div>
	
    {#if isUploading}
  <div class="card p-4 mb-4 bg-surface-800">
   <h4 class="h4 mb-2">Ingestion Progress</h4>
   <ProgressBar label="Ingestion" value={uploadProgress} max={100} />
   <div class="flex justify-between mt-1 text-sm">
    <span>Processing {Math.round((uploadProgress / 100) * (files?.length || 0))} / {files?.length} files</span>
    <span>{Math.round(uploadProgress)}%</span>
   </div>
  </div>
 {/if}

    <!-- Drag and Drop Zone -->
 <!-- svelte-ignore a11y-click-events-have-key-events -->
    <!-- svelte-ignore a11y-no-static-element-interactions -->
	<div
		class="card p-10 flex flex-col items-center justify-center border-2 border-dashed transition-colors cursor-pointer min-h-[200px]"
		class:border-primary-500={isDragging}
		class:bg-surface-800={isDragging}
		class:border-surface-500={!isDragging}
		on:dragover={handleDragOver}
		on:dragleave={handleDragLeave}
		on:drop={handleDrop}
        on:click={() => document.getElementById('fileInput')?.click()}
	>
        <input type="file" id="fileInput" multiple class="hidden" on:change={handleFileSelect} />
		{#if files && files.length > 0}
			<div class="text-center">
				<p class="font-bold text-xl">{files.length} file(s) selected</p>
				<ul class="list-disc list-inside text-sm mt-4 text-left inline-block">
                    {#each Array.from(files) as file}
                        <li>{file.name}</li>
                    {/each}
                </ul>
			</div>
		{:else}
			<div class="text-center">
                <p class="text-2xl mb-2">📥</p>
                <p class="text-lg">Drag & drop source materials here</p>
                <p class="text-sm opacity-50">PDF, TXT, MD supported</p>
            </div>
		{/if}
	</div>

	{#if $engramStore.status === 'training'}
		<div class="card p-4 mb-4 bg-surface-800">
			<h4 class="h4 mb-2">Training Progress</h4>
			<ProgressBar label="Training" value={trainingProgress} max={100} />
			<div class="flex justify-between mt-1 text-sm">
				<span>{uploadStatus}</span>
				<span>{trainingProgress}%</span>
			</div>
		</div>
	{/if}

	<div class="card p-4 flex justify-between items-center bg-surface-800">
	       <div class="text-primary-400 font-mono flex-1 mr-4">
	           {#if uploadStatus && $engramStore.status !== 'training'}
	               > {uploadStatus}
	           {/if}
	       </div>
	       
	       <div class="flex gap-4">
	           <button
	               class="btn variant-filled-secondary"
	               disabled={!files || isUploading || $engramStore.status === 'training'}
	               on:click={ingestFiles}
	           >
	               {isUploading ? 'Ingesting...' : '1. Ingest Data'}
	           </button>

	           <button
	               class="btn variant-filled-primary"
	               disabled={$engramStore.status === 'training'}
	               on:click={trainEngram}
	           >
	               {#if $engramStore.status === 'training'}
	                   Processing...
	               {:else}
	                   2. Train Engram
	               {/if}
	           </button>
	       </div>
	</div>

	   <hr class="opacity-30" />

	   <!-- My Engrams -->
	   <div class="space-y-4">
	       <h3 class="h3">My Engrams</h3>
	       {#if engrams.length === 0}
	           <p class="opacity-50 italic">No engrams created yet.</p>
	       {:else}
	           <div class="grid gap-4">
	               {#each engrams as engram}
	                   <div class="card p-4 variant-soft-surface flex justify-between items-start">
	                       <div>
	                           <div class="flex items-center gap-2">
	                               <p class="font-bold text-lg">{engram.name}</p>
	                               <span class="badge variant-filled-surface text-xs">{new Date(engram.created_at).toLocaleDateString()}</span>
	                           </div>
	                           <p class="mt-2 text-sm opacity-90 italic">"{engram.description || 'No description available.'}"</p>
	                       </div>
	                       <button class="btn btn-sm variant-filled-error" on:click={() => deleteEngram(engram.id)}>Delete</button>
	                   </div>
	               {/each}
	           </div>
	       {/if}
	   </div>

	   <!-- Data Management -->
	   <div class="card p-4 bg-surface-800">
	       <div class="flex justify-between items-center">
	           <div>
	               <h3 class="h3">Training Data</h3>
	               <p class="text-sm opacity-70">Review and clean up uploaded memories before training.</p>
	           </div>
	           <button class="btn variant-ringed-primary" on:click={toggleMemories}>
	               {showMemories ? 'Hide Data' : 'Manage Data'}
	           </button>
	       </div>
	       
	       {#if showMemories}
	           <div class="mt-4 max-h-96 overflow-y-auto space-y-2 border-t border-surface-600 pt-4">
	               {#if memories.length === 0}
	                   <p class="text-center opacity-50 py-4">No data found in Memory Stream.</p>
	               {/if}
	               {#each memories as memory}
	                   <div class="card p-3 variant-soft-surface flex justify-between items-start text-sm group hover:variant-filled-surface transition-colors">
	                       <div class="flex-1 mr-4">
	                           <span class="opacity-50 text-xs block mb-1">{new Date(memory.timestamp).toLocaleString()}</span>
	                           <p class="line-clamp-2">{memory.content}</p>
	                       </div>
	                       <button class="btn-icon btn-icon-sm variant-filled-error opacity-0 group-hover:opacity-100 transition-opacity" on:click={() => deleteMemory(memory.id)}>✕</button>
	                   </div>
	               {/each}
	           </div>
	       {/if}
	   </div>
</div>
