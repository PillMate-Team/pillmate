# Development Roadmap

## Priority 1: Clean Up Overlapping AI Features
- [x] Compare `backend-ai /chat/medication-advice` and `backend-core /api/recommend/recommend/{user_id}`.
- [x] Decide final AI medication advice owner.
- [x] Prefer `backend-ai` for AI answer generation.
- [x] Keep `backend-core` responsible for patient data and chat history.
- [x] Remove duplicate `backend-core /api/recommend/recommend/{user_id}` flow.

## Priority 2: Medication Schedule and Logs
- [x] Create `medication_schedules` table.
- [x] Create `medication_logs` table.
- [x] Add today's medication list API.
- [x] Add medication taken API.
- [x] Add missed/skipped status.
- [x] Calculate adherence rate.
- [x] Reflect adherence in PDF report.

## Priority 3: Chatbot Improvements
- [x] PDF/patient context based chatbot
- [x] Conversation history
- [x] Fixed answer format
- [x] Chat history DB save
- [x] User-specific session management
- [x] Detect danger symptoms.
- [x] Extract drug names from user message.
- [x] Run DUR check for detected new drugs.
- [x] Compare new drug with existing medications.
- [x] Return optional structured JSON for Flutter UI.

## Priority 4: OCR Registration Flow
- [x] Separate OCR registration from interaction analysis.
- [x] Refactor `main_logic.py`.
- [x] Add OCR-specific runner or service.
- [x] Return medication candidates from OCR.
- [x] Let user select candidates.
- [x] Save selected medication through core API.

## Priority 5: Interaction Analysis
- [x] On new medication add, fetch existing user medications.
- [x] Send existing drugs plus new drug to `/interactions`.
- [x] Show safe/caution/risk result.
- [x] Let user confirm before registration.

## Priority 6: Flutter App
- [ ] Create Flutter project.
- [ ] Login/signup screens.
- [ ] Medication list screen.
- [ ] Medication search screen.
- [ ] OCR camera screen.
- [ ] Reminder setup screen.
- [ ] Today's medication check screen.
- [ ] Chatbot screen.
- [ ] PDF download screen.
- [ ] Pharmacy map screen.

## Priority 7: Documentation
- [ ] Keep this LLM wiki updated after every major feature.
- [ ] Add API examples.
- [ ] Add DB diagram.
- [ ] Add flow diagrams.
- [ ] Add team decision records.
