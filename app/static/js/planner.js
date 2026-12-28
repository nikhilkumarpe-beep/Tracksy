const hubs = {
    Bengaluru: [12.9716, 77.5946], Chennai: [13.0827, 80.2707],
    Mumbai: [19.0760, 72.8777], Delhi: [28.7041, 77.1025],
    Hyderabad: [17.3850, 78.4867], Kolkata: [22.5726, 88.3639],
    London: [51.5074, -0.1278], 'New York': [40.7128, -74.0060],
    Hamburg: [53.5511, 9.9937], Tokyo: [35.6762, 139.6503]
};
const countries = {London: 'United Kingdom', 'New York': 'United States', Hamburg: 'Germany', Tokyo: 'Japan'};
const field = id => document.getElementById(id);
const form = field('order-form');
const book = field('book');
for (const city of Object.keys(hubs)) {
    field('origin').add(new Option(city, city));
    field('destination').add(new Option(city, city));
}
field('destination').value = 'Chennai';
const scenario = new URLSearchParams(location.search);
if (Object.hasOwn(hubs, scenario.get('origin')) && Object.hasOwn(hubs, scenario.get('dest')) &&
    ['air', 'rail', 'road'].includes(scenario.get('mode')) && Number(scenario.get('kg')) > 0 &&
    Number(scenario.get('kg')) <= 5000) {
    field('origin').value = scenario.get('origin');
    field('destination').value = scenario.get('dest');
    field('mode').value = scenario.get('mode');
    field('weight').value = scenario.get('kg');
}
let quotedOrder;
let revision = 0;
function resetQuote() {
    revision++;
    quotedOrder = null;
    book.hidden = true;
    book.disabled = false;
    field('compare').hidden = true;
    field('alternatives').replaceChildren();
    field('metrics').replaceChildren();
    field('feedback').textContent = '';
    field('summary').textContent = 'Calculate a quote for these shipment details.';
}
let timer;
function scheduleQuote() {
    clearTimeout(timer);
    resetQuote();
    if (form.checkValidity()) timer = setTimeout(() => form.requestSubmit(), 280);
}
form.addEventListener('input', scheduleQuote);
field('swap').addEventListener('click', () => {
    const origin = field('origin');
    const destination = field('destination');
    [origin.value, destination.value] = [destination.value, origin.value];
    scheduleQuote();
});
form.addEventListener('submit', async event => {
    event.preventDefault();
    clearTimeout(timer);
    resetQuote();
    const request = revision;
    const origin = field('origin').value;
    const dest = field('destination').value;
    if (origin === dest) {
        field('feedback').textContent = 'Choose two different hubs.';
        return;
    }
    field('summary').textContent = origin + ' → ' + dest + ' · Updating estimate…';
    const payload = {
        origin_city: origin, origin_country: countries[origin] || 'India', origin_address: origin + ' hub',
        origin_lat: hubs[origin][0], origin_lon: hubs[origin][1],
        dest_city: dest, dest_country: countries[dest] || 'India', dest_address: dest + ' hub',
        dest_lat: hubs[dest][0], dest_lon: hubs[dest][1],
        weight_kg: field('weight').valueAsNumber, volume_m3: field('volume').valueAsNumber,
        goods_type: field('goods').value.trim(), transport_mode: field('mode').value
    };
    try {
        const q = await Tracksy.fetch('/orders/quote', {method:'POST', body:JSON.stringify(payload)});
        if (request !== revision) return;
        field('summary').textContent = origin + ' → ' + dest + ' · ' + q.mode;
        for (const [label, value] of Object.entries({'Distance': q.distance_km+' km', 'Estimated cost': '$'+q.cost_usd.toFixed(2), 'Transit time': q.estimated_hours+' hours', 'Emissions': q.carbon_kg+' kg CO₂'})) {
            const term = document.createElement('dt');
            const amount = document.createElement('dd');
            term.textContent = label;
            amount.textContent = value;
            field('metrics').append(term, amount);
        }
        quotedOrder = payload;
        book.hidden = false;
        field('compare').hidden = false;
        field('compare').disabled = false;
    } catch (error) {
        if (request === revision) {
            field('summary').textContent = 'Estimate unavailable';
            field('feedback').textContent = error.message + '. Select Calculate quote to retry.';
        }
    }
});
const compare = field('compare');
const alternatives = field('alternatives');
compare.addEventListener('click', async () => {
    if (!quotedOrder || form.inert) return;
    book.disabled = true;
    const request = revision;
    const snapshot = quotedOrder;
    compare.disabled = true;
    alternatives.textContent = 'Comparing estimates…';
    const modes = [...field('mode').options];
    const results = await Promise.allSettled(modes.map(option =>
        Tracksy.fetch('/orders/quote', {
            method: 'POST',
            body: JSON.stringify({...snapshot, transport_mode: option.value})
        })
    ));
    if (request !== revision) return;
    compare.disabled = false;
    book.disabled = false;
    const rows = results.flatMap((result, i) => result.status === 'fulfilled'
        ? [{...result.value, option: modes[i]}] : []);
    alternatives.replaceChildren();
    if (!rows.length) {
        alternatives.textContent = 'No estimates available. Try again.';
        return;
    }
    const sort = document.createElement('select');
    const label = document.createElement('label');
    label.textContent = 'Rank estimates by';
    label.append(sort);
    for (const [key, title] of Object.entries({
        cost_usd: 'Lowest price', estimated_hours: 'Fastest arrival', carbon_kg: 'Lowest emissions'
    })) sort.add(new Option(title, key));
    const limits = document.createElement('fieldset');
    const legend = document.createElement('legend');
    legend.textContent = 'Comparison limits (optional)';
    limits.append(legend);
    const filters = Object.entries({
        cost_usd: 'Budget ($)', estimated_hours: 'Max hours', carbon_kg: 'Max kg CO₂'
    }).map(([key, title]) => {
        const wrapper = document.createElement('label');
        wrapper.textContent = title;
        const input = document.createElement('input');
        input.type = 'number';
        input.min = '0';
        input.step = 'any';
        input.placeholder = 'Any';
        input.oninput = render;
        wrapper.append(input);
        limits.append(wrapper);
        return {key, input};
    });
    const clear = document.createElement('button');
    clear.type = 'button';
    clear.textContent = 'Clear limits';
    clear.onclick = () => {
        for (const {input} of filters) input.value = '';
        render();
    };
    limits.append(clear);
    const report = document.createElement('p');
    const list = document.createElement('ol');
    function render() {
        list.replaceChildren();
        const valid = filters.every(({input}) => input.validity.valid);
        const matches = rows.filter(row => filters.every(({key, input}) =>
            input.value === '' || row[key] <= input.valueAsNumber));
        const selected = matches.some(row => row.option.selected);
        book.disabled = !valid || !selected;
        if (!valid) {
            report.textContent = 'Enter zero or a positive number for each limit.';
            return;
        }
        report.textContent = matches.length
            ? matches.length + ' of ' + rows.length + ' estimates match.'
            : 'No estimates match. Increase or clear a limit.';
        if (!selected && matches.length) report.textContent += ' Choose a matching mode to book.';
        matches.sort((a, b) => a[sort.value] - b[sort.value]);
        for (const row of matches) {
            const item = document.createElement('li');
            const use = document.createElement('button');
            use.type = 'button';
            use.textContent = row.option.text + (row.option.selected ? ' · Selected' : ' · Use estimate');
            use.disabled = row.option.selected;
            use.onclick = () => {
                if (request !== revision) return;
                field('mode').value = row.option.value;
                form.requestSubmit();
            };
            item.append('$' + row.cost_usd.toFixed(2) + ' · ' + row.estimated_hours +
                ' h · ' + row.carbon_kg + ' kg CO₂', use);
            list.append(item);
        }
    }
    sort.onchange = render;
    alternatives.append(label, limits, report, list);
    if (rows.length < modes.length) alternatives.append('Some modes are unavailable. Retry comparison.');
    render();
});

book.addEventListener('click', async () => {
    if (!quotedOrder || book.disabled) return;
    revision++;
    alternatives.replaceChildren();
    compare.hidden = true;
    book.disabled = true;
    form.inert = true;
    book.textContent = 'Booking…';
    field('feedback').textContent = 'Sending your shipment to dispatch…';
    try {
        const order = await Tracksy.fetch('/orders/', {method:'POST', body:JSON.stringify(quotedOrder)});
        field('feedback').textContent = 'Shipment booked. Tracking ID: ' + order.tracking_id;
        const link = document.createElement('a');
        link.href = '/track/' + encodeURIComponent(order.tracking_id);
        link.textContent = 'Open tracking';
        field('feedback').append(' · ', link);
        book.hidden = true;
        quotedOrder = null;
    } catch (error) {
        compare.hidden = compare.disabled = false;
        field('feedback').textContent = error.message;
    } finally {
        book.disabled = false;
        book.textContent = 'Confirm shipment';
        form.inert = false;
    }
});

scheduleQuote();
