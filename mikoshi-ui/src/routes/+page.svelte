<script>
    import { onMount } from 'svelte';
    import { goto } from '$app/navigation';
    
    // Redirect to upload for now
    onMount(() => {
        goto('/upload');
    });
</script>

<div class="flex items-center justify-center h-full">
    <div class="card p-4 variant-filled-surface">
        <h2 class="h2">Welcome to Mikoshi</h2>
        <p>Redirecting to upload...</p>
    </div>
</div>
