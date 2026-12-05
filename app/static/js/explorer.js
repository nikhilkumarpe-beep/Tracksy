(() => {
    const byId = id => document.getElementById('dispatch-' + id);
    const search = byId('search'), mode = byId('mode'), list = byId('list');
    const count = byId('count'), filters = byId('statuses'), refresh = byId('refresh');
    let shipments = [], selectedStatus = '';
    const readable = value => value.replaceAll('_', ' ');
    function node(tag, text) {
        const el = document.createElement(tag);
        el.textContent = text;
        return el;
    }
    function showShipment(shipment) {
        const card = document.createElement('details');
        const summary = document.createElement('summary');
        summary.append(node('strong', shipment.origin_city + ' → ' + shipment.dest_city),
            node('small', shipment.tracking_id), node('span', readable(shipment.status)));
        const body = document.createElement('div');
        body.className = 'detail-body';
        const tracking = node('a', 'Open shipment tracking →');
        tracking.href = '/track/' + encodeURIComponent(shipment.tracking_id);
        body.append(node('p', [shipment.goods_type, shipment.weight_kg + ' kg', shipment.transport_mode].join(' · ')),
            node('p', shipment.estimated_eta ? 'Estimated arrival: ' + Tracksy.formatDate(shipment.estimated_eta) : 'Awaiting arrival estimate'), tracking);
        card.append(summary, body);
        return card;
    }
    function render() {
        const query = search.value.trim().toLowerCase();
        const matching = shipments.filter(s => (!mode.value || s.transport_mode === mode.value) &&
            [s.origin_city, s.dest_city, s.tracking_id, s.goods_type].join(' ').toLowerCase().includes(query));
        const statuses = [...new Set(shipments.map(s => s.status))].sort();
        if (!statuses.includes(selectedStatus)) selectedStatus = '';
        filters.replaceChildren(...['', ...statuses].map(status => {
            const total = matching.filter(s => !status || s.status === status).length;
            const button = node('button', (status ? readable(status) : 'All shipments') + ' · ' + total);
            button.setAttribute('aria-pressed', String(status === selectedStatus));
            button.onclick = () => {
                selectedStatus = status;
                render();
                filters.querySelector('[aria-pressed="true"]').focus();
            };
            return button;
        }));
        const visible = matching.filter(s => !selectedStatus || s.status === selectedStatus);
        count.textContent = visible.length ? visible.length + ' of ' + shipments.length + ' shipments' : 'No matching shipments.';
        list.replaceChildren(...visible.map(showShipment));
    }
    async function load() {
        refresh.disabled = true;
        count.textContent = 'Loading shipments…';
        try {
            shipments = await Tracksy.fetch('/orders/');
            const previous = mode.value;
            const modes = [...new Set(shipments.map(s => s.transport_mode))].sort();
            mode.replaceChildren(new Option('All modes', ''), ...modes.map(m => new Option(m, m)));
            if (modes.includes(previous)) mode.value = previous;
            render();
        } catch {
            count.textContent = 'Could not load shipments. Use Refresh to try again.';
        } finally {
            refresh.disabled = false;
        }
    }
    search.addEventListener('input', render);
    mode.addEventListener('change', render);
    refresh.addEventListener('click', load);
    load();
})();
