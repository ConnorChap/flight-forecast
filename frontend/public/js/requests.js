const API_PREDICT_URL = 'http://localhost:8081/api/predict';

const ALLOWED_CARRIERS = new Set(['UA', 'WN']);

const ALLOWED_ORIGINS = [
    'ABQ', 'ALB', 'AMA', 'ANC', 'ATL', 'AUS', 'AVL', 'BDL', 'BHM', 'BIL',
    'BLI', 'BNA', 'BOI', 'BOS', 'BTV', 'BUF', 'BUR', 'BWI', 'BZN', 'CHS',
    'CID', 'CLE', 'CLT', 'CMH', 'COS', 'CVG', 'DAL', 'DAY', 'DCA', 'DFW',
    'DRO', 'DSM', 'DTW', 'ECP', 'EGE', 'ELP', 'EUG', 'EWR', 'FAI', 'FAR',
    'FAT', 'FCA', 'FLL', 'FSD', 'GEG', 'GJT', 'GRR', 'GSP', 'GTF', 'HDN',
    'HNL', 'HOU', 'IAD', 'IAH', 'ICT', 'IDA', 'IND', 'JAC', 'JAX', 'KOA',
    'LAS', 'LAX', 'LBB', 'LGA', 'LGB', 'LIH', 'LIT', 'MAF', 'MCI', 'MCO',
    'MDW', 'MEM', 'MFR', 'MIA', 'MKE', 'MSN', 'MSO', 'MSP', 'MSY', 'MTJ',
    'MYR', 'OAK', 'OGG', 'OKC', 'OMA', 'ONT', 'ORD', 'ORF', 'PBI', 'PDX',
    'PHL', 'PHX', 'PIT', 'PNS', 'PSC', 'PSP', 'PVD', 'PWM', 'RAP', 'RDM',
    'RDU', 'RIC', 'RNO', 'RSW', 'SAN', 'SAT', 'SAV', 'SBA', 'SBP', 'SDF',
    'SEA', 'SFO', 'SJC', 'SJU', 'SLC', 'SMF', 'SNA', 'SRQ', 'STL', 'SYR',
    'TPA', 'TUL', 'TUS', 'TVC', 'TYS', 'XNA'
];
const ALLOWED_ORIGIN_SET = new Set(ALLOWED_ORIGINS);

const form = document.getElementById('prediction-form');
const carrierInput = document.getElementById('carrier-code');
const originInput = document.getElementById('origin-airport');
const dateInput = document.getElementById('flight-date');
const timeInput = document.getElementById('scheduled-arrival-time');
const submitBtn = document.getElementById('submit-btn');

const resultArea = document.getElementById('result-area');
const loadingState = document.getElementById('loading-state');
const errorState = document.getElementById('error-state');
const errorMessage = document.getElementById('error-message');
const successState = document.getElementById('success-state');
const predictionValue = document.getElementById('prediction-value');
const predictionBadge = document.getElementById('prediction-badge');
const routeOrigin = document.getElementById('route-origin');
const riskMeterFill = document.getElementById('risk-meter-fill');
const predictionSummary = document.getElementById('prediction-summary');

// Populate origin airport datalist with documented dataset codes.
const originDatalist = document.getElementById('origin-airports');
ALLOWED_ORIGINS.forEach(code => {
    const option = document.createElement('option');
    option.value = code;
    originDatalist.appendChild(option);
});

function setFieldError(inputEl, errorElId, message) {
    const errorEl = document.getElementById(errorElId);
    errorEl.textContent = message;
    if (message) {
        inputEl.setAttribute('aria-invalid', 'true');
    } else {
        inputEl.removeAttribute('aria-invalid');
    }
}

function validateForm() {
    let firstInvalid = null;

    const carrier = carrierInput.value.trim().toUpperCase();
    if (!carrier) {
        setFieldError(carrierInput, 'carrier-error', 'Please select an airline carrier.');
        firstInvalid = firstInvalid || carrierInput;
    } else if (!ALLOWED_CARRIERS.has(carrier)) {
        setFieldError(carrierInput, 'carrier-error', 'Carrier must be UA or WN.');
        firstInvalid = firstInvalid || carrierInput;
    } else {
        setFieldError(carrierInput, 'carrier-error', '');
    }

    const origin = originInput.value.trim().toUpperCase();
    originInput.value = origin;
    if (!origin) {
        setFieldError(originInput, 'origin-error', 'Please enter a 3-letter origin airport code.');
        firstInvalid = firstInvalid || originInput;
    } else if (origin === 'DEN') {
        setFieldError(originInput, 'origin-error', 'Origin cannot be DEN (destination is fixed to DEN).');
        firstInvalid = firstInvalid || originInput;
    } else if (!/^[A-Z]{3}$/.test(origin) || !ALLOWED_ORIGIN_SET.has(origin)) {
        setFieldError(originInput, 'origin-error', 'Enter a supported 3-letter origin airport code (e.g., ORD).');
        firstInvalid = firstInvalid || originInput;
    } else {
        setFieldError(originInput, 'origin-error', '');
    }

    const flightDate = dateInput.value;
    if (!flightDate) {
        setFieldError(dateInput, 'date-error', 'Please choose a flight date.');
        firstInvalid = firstInvalid || dateInput;
    } else {
        setFieldError(dateInput, 'date-error', '');
    }

    const arrivalTime = timeInput.value;
    if (!arrivalTime) {
        setFieldError(timeInput, 'time-error', 'Please enter the scheduled arrival time at DEN.');
        firstInvalid = firstInvalid || timeInput;
    } else {
        setFieldError(timeInput, 'time-error', '');
    }

    if (firstInvalid) {
        firstInvalid.focus();
        return null;
    }

    return {
        carrier_code: carrier,
        origin_airport: origin,
        flight_date: flightDate,
        scheduled_arrival_time: arrivalTime,
        destination_airport: 'DEN'
    };
}

function showStatus(mode) {
    resultArea.hidden = false;
    loadingState.hidden = mode !== 'loading';
    errorState.hidden = mode !== 'error';
    successState.hidden = mode !== 'success';
}

// Keep cutoffs in sync with risk label in backend/server/server.py
function getRiskTier(probability) {
    if (probability >= 0.3) {
        return { label: 'High Risk', badgeClass: 'badge-high', barColor: '#dc2626' };
    }
    if (probability >= 0.15) {
        return { label: 'Moderate Risk', badgeClass: 'badge-moderate', barColor: '#d97706' };
    }
    return { label: 'Low Risk', badgeClass: 'badge-low', barColor: '#16a34a' };
}

function renderPrediction(data, payload) {
    const rawProb = data.delay_probability ?? data.probability;
    if (typeof rawProb === 'number' && !Number.isNaN(rawProb)) {
        const pct = Math.round(rawProb * 100);
        const tier = getRiskTier(rawProb);
        predictionValue.textContent = `${pct}% chance of 15+ min delay`;
        predictionBadge.textContent = data.risk_label || tier.label;
        predictionBadge.className = `prediction-badge ${tier.badgeClass}`;

        riskMeterFill.style.width = '0%';
        riskMeterFill.style.backgroundColor = tier.barColor;
        requestAnimationFrame(() => {
            riskMeterFill.style.width = `${pct}%`;
        });
    } else if (data.prediction !== undefined) {
        predictionValue.textContent = String(data.prediction);
        predictionBadge.textContent = data.risk_label || 'Estimate';
        predictionBadge.className = 'prediction-badge';
        riskMeterFill.style.width = '0%';
    } else {
        predictionValue.textContent = 'Prediction received';
        predictionBadge.textContent = 'Estimate';
        predictionBadge.className = 'prediction-badge';
        riskMeterFill.style.width = '0%';
    }

    routeOrigin.textContent = payload.origin_airport;
    predictionSummary.textContent =
        `Carrier: ${payload.carrier_code} · Date: ${payload.flight_date} · Scheduled Arrival: ${payload.scheduled_arrival_time} (DEN local)`;
    showStatus('success');
}

originInput.addEventListener('input', () => {
    originInput.value = originInput.value.toUpperCase();
    if (originInput.getAttribute('aria-invalid') === 'true') {
        setFieldError(originInput, 'origin-error', '');
    }
});

[carrierInput, dateInput, timeInput].forEach(el => {
    const errorIdMap = {
        'carrier-code': 'carrier-error',
        'flight-date': 'date-error',
        'scheduled-arrival-time': 'time-error'
    };
    el.addEventListener('change', () => {
        if (el.getAttribute('aria-invalid') === 'true') {
            setFieldError(el, errorIdMap[el.id], '');
        }
    });
});

form.addEventListener('submit', async event => {
    event.preventDefault();

    const payload = validateForm();
    if (!payload) {
        return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = 'Predicting...';
    showStatus('loading');

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 5000);

    try {
        const response = await fetch(API_PREDICT_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
            signal: controller.signal
        });

        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
            throw new Error(data.error || data.message || `Server returned ${response.status}.`);
        }

        renderPrediction(data, payload);
    } catch (err) {
        if (err.name === 'AbortError') {
            errorMessage.textContent = 'Request timed out after 5 seconds. Please check that the backend is running and try again.';
        } else {
            errorMessage.textContent = err.message || 'Unable to connect to the prediction backend.';
        }
        showStatus('error');
    } finally {
        clearTimeout(timeoutId);
        submitBtn.disabled = false;
        submitBtn.textContent = 'Predict Delay';
    }
});
