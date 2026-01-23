import { writable } from 'svelte/store';

export type EngramStatus = 'idle' | 'training' | 'compiled';

export interface EngramState {
	activeEngramId: string | null;
	status: EngramStatus;
}

const initialState: EngramState = {
	activeEngramId: null,
	status: 'idle'
};

function createEngramStore() {
	const { subscribe, set, update } = writable<EngramState>(initialState);

	return {
		subscribe,
		setActiveEngram: (id: string) => update(s => ({ ...s, activeEngramId: id })),
		setStatus: (status: EngramStatus) => update(s => ({ ...s, status })),
		reset: () => set(initialState)
	};
}

export const engramStore = createEngramStore();
