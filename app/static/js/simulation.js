/**
 * Tracksy Simulation Demo Engine
 * Manages automated vehicle movement and disruption triggers
 */

const SimulationEngine = {
    isActive: false,
    interval: null,

    toggle() {
        this.isActive = !this.isActive;
        const btn = document.getElementById('btn-simulation');
        if (this.isActive) {
            btn.classList.add('bg-teal', 'text-navy');
            btn.innerText = 'Live positions on';
            this.start();
        } else {
            btn.classList.remove('bg-teal', 'text-navy');
            btn.innerText = 'Live positions off';
            this.stop();
        }
    },

    async start() {
        const generation = this.generation = (this.generation || 0) + 1;
        const poll = async () => {
            try {
                const data = await Tracksy.fetch('/tracking/positions');
                if (this.isActive && generation === this.generation) {
                    mapManager.updateVehiclePositions(data);
                }
            } catch (error) {
                if (this.isActive && generation === this.generation) {
                    Tracksy.toast('Live positions unavailable', 'error');
                    this.toggle();
                }
                return;
            }
            if (this.isActive && generation === this.generation) {
                this.interval = setTimeout(poll, 5000);
            }
        };
        await poll();
    },

    stop() {
        clearTimeout(this.interval);
    },

    async triggerDisruption() {
        try {
            const result = await Tracksy.fetch('/disruptions/simulate', { method: 'POST' });
            Tracksy.toast(`🚨 Disruption Triggered: ${result.description}`, 'error');
            
        } catch (e) {
            Tracksy.toast('Simulation error', 'error');
        }
    }
};
