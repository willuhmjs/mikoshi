<script lang="ts">
	import '../app.postcss';
	import { AppShell, AppBar } from '@skeletonlabs/skeleton';
	
	// Floating UI for Popups
	import { computePosition, autoUpdate, flip, shift, offset, arrow } from '@floating-ui/dom';
	import { storePopup } from '@skeletonlabs/skeleton';
	storePopup.set({ computePosition, autoUpdate, flip, shift, offset, arrow });
    
    import { engramStore } from '../stores/engramStore';
</script>

<AppShell>
	<svelte:fragment slot="header">
		<AppBar>
			<svelte:fragment slot="lead">
				<strong class="text-xl uppercase text-primary-500">Mikoshi</strong>
			</svelte:fragment>
			<svelte:fragment slot="trail">
				<a class="btn btn-sm variant-ghost-surface" href="/upload">Upload</a>
			             <a class="btn btn-sm variant-ghost-surface" href="/generate">Generate</a>
			             <a class="btn btn-sm variant-ghost-surface" href="/chat">Chat</a>
				<span class="divider-vertical h-6" />
			             <div class="badge variant-soft-secondary">Status: {$engramStore.status}</div>
			</svelte:fragment>
		</AppBar>
	</svelte:fragment>
	<div class="container mx-auto p-8">
        <slot />
    </div>
</AppShell>
