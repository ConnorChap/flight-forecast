# Prediction Form & Result Layout (Draft)

> **Related Issue:** [#15 — Draft the prediction form and result layout](https://github.com/ConnorChap/flight-forecast/issues/15)  
> **Scope:** Denver International Airport (`DEN`) arrivals only (`ArrDel15` — likelihood of arriving 15+ minutes late).

---

## 1. User Path

1. **Enter flight details**: The user enters their flight's carrier, origin airport, flight date, and scheduled arrival time at `DEN` (`DEN` is shown as a fixed, read-only destination).
2. **Submit**: The user clicks **Predict Delay**. Client-side validation runs before any network request is sent. If any field is missing or malformed, inline error messages appear and focus moves to the first invalid field.
3. **Wait (loading)**: While `POST /api/predict` is in flight, the submit button is disabled (`Predicting...`) and a loading indicator appears in the result container so the page layout stays stable.
4. **View prediction (or error)**:
   - **Success**: The result card displays the estimated delay likelihood (e.g., percentage + risk label), echoes the submitted flight summary, and includes the scope note.
   - **Error**: If the backend is unreachable or returns an error (`4xx`/`5xx`), a clear error banner appears in the result container with a retry prompt.

---

## 2. Wireframe / Layout Sketch

```text
+------------------------------------------------------------------+
|  DEN Flight Delay Estimator                                      |
|  Estimate arrival delay risk (15+ min) at Denver International   |
+------------------------------------------------------------------+
|  [i] Scope Note: This tool estimates delay likelihood from       |
|      historical flight and weather patterns. It does not look up |
|      or verify live flight status.                               |
+------------------------------------------------------------------+
|  Flight Details                                                  |
|                                                                  |
|  Airline / Carrier *          Origin Airport *                   |
|  [ Select or code (e.g. UA) ] [ 3-letter IATA (e.g. ORD)      ]  |
|  ! Please select a carrier.   ! Enter a 3-letter code (e.g. ORD) |
|                                                                  |
|  Flight Date *                Scheduled Arrival Time (DEN) *     |
|  [ YYYY-MM-DD               ] [ HH:MM (e.g. 16:10)            ]  |
|  ! Choose a valid date.       ! Enter scheduled arrival time.    |
|                                                                  |
|  Arrival Airport                                                 |
|  [ DEN — Denver International Airport (Fixed) ]  (read-only)     |
|                                                                  |
|  [ Predict Delay ]   (disabled + "Predicting..." while loading)  |
+------------------------------------------------------------------+
|  Prediction Result / Status Area  (aria-live="polite")           |
|                                                                  |
|  [Loading state]                                                 |
|    (spinner) Estimating delay likelihood...                      |
|                                                                  |
|  [Error state]                                                   |
|    [!] Could not get a prediction right now. Please try again.   |
|                                                                  |
|  [Success state]                                                 |
|    +----------------------------------------------------------+  |
|    |  Estimated Delay Risk (15+ min late):  34% (Moderate)    |  |
|    |  Flight: UA · ORD -> DEN · 2026-10-15 · Sched Arr 16:10  |  |
|    |  Note: Historical pattern estimate, not a live update.   |  |
|    +----------------------------------------------------------+  |
+------------------------------------------------------------------+
```

*Responsive behavior:* On narrow/mobile screens, the 2-column field pairs stack into a single column while keeping the same field order, inline error placement, and result area below the submit button.

---

## 3. UI Element Placement Decisions

| UI Element | Placement | Behavior |
|---|---|---|
| **Validation messages** | Inline directly below each invalid input | Shown on submit (or blur after first touch); cleared as soon as the field becomes valid. |
| **Loading status** | Submit button (`Predicting...`) + result container | Button disables to prevent duplicate submits; spinner + status text appear in the result area. |
| **Prediction result** | Dedicated card directly below the form | Displays delay probability (`ArrDel15`), risk label, and echoed flight inputs. |
| **Scope note** | Banner above the form + compact reminder in result card | Makes clear before and after submission that the output is a historical estimate, not live flight status. |

---

## 4. Planned Form Fields

Fields are restricted to pre-flight inputs supported by `frontend/README.md` and `model/data/clean/den-arrivals-cleaned.csv`:

| UI Label | Input Type | Client Validation | Example | Documented Field |
|---|---|---|---|---|
| **Airline / Carrier** | `<select>` or 2-char text | Required; valid 2-letter carrier code | `UA` | `Carrier Code` / `Reporting_Airline` |
| **Origin Airport** | Text (uppercase) / datalist | Required; 3-letter IATA code, `!== DEN` | `ORD` | `Origin Airport` / `Origin` |
| **Flight Date** | `<input type="date">` | Required; valid calendar date | `2026-10-15` | `Date (MM/DD/YYYY)` / `FlightDate` |
| **Scheduled Arrival Time** | `<input type="time">` | Required; valid `HH:MM` (24h or localized) | `16:10` | `Scheduled Arrival Time` / `CRSArrTime` |
| **Arrival Airport** | Read-only text | Fixed to `DEN` (not user-editable) | `DEN` | `Dest` (`DEN`) |

### Excluded Fields (Post-Flight / Not User-Entered)
- **Post-flight actuals** listed in the root `README.md` table (`Actual Arrival Time`, `Actual Elapsed Time`, `Arrival Delay`, `Wheels-on Time`, `Taxi-In Time`, `Delay Carrier/Weather/NAS/Security/Late Aircraft`) are **excluded** because they are unknown before arrival.
- **Weather fields** (`tmpf`, `sknt`, `gust`, `vsby`, `p01i`, `wxcodes`, `skyc1` in `model/data/clean/den-weather.csv`) are **excluded** from the form because the backend fetches forecast weather for the flight's date/time.

---

## 5. Review Checklist for Backend & ML Owners

Please confirm these items before frontend implementation begins:

1. **API Contract (`backend/server/server.py`)**: Currently only `GET /api/hello` exists. Confirm the `POST /api/predict` request JSON keys (e.g., `carrier_code`, `origin`, `flight_date`, `scheduled_arrival_time`) and response JSON keys (e.g., `delay_probability`, `prediction_label`).
2. **Scheduled Departure Time (`CRSDepTime`)**: `frontend/README.md` lists `Scheduled departure time`, but `model/data/clean/den-arrivals-cleaned.csv` only has `Scheduled Arrival Time`. Confirm that `CRSDepTime` should be omitted from the form.
3. **Optional `Flight Number` / `Tail Number`**: Both columns exist in `den-arrivals-cleaned.csv` and `README.md`, but are omitted from `frontend/README.md`. Confirm whether the ML model uses them or drops them.
4. **Carrier & Origin Format**: Confirm whether the API expects 2-letter carrier codes (`UA`, `WN`, `NK`) and 3-letter IATA codes (`ORD`), and whether unknown/unseen categories are handled gracefully.
