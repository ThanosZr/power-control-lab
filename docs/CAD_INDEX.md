# CAD · οδηγός πλάνου και ενσωμάτωσης

Αναθεώρηση εγγράφων 0.18 · 29/11/2026 · lab-cad-0.14.0-assemblies. T014 isolated assembly document and rigid instances; parent T013 `a9b2115` / CI 46109448535 (4/4, native/browser PASS). Final T014 CI required on actual HEAD. No PCL integration; both private gates remain open.

**CAD-T014:** [Assembly document, instances and rigid transforms](CAD_ASSEMBLY_CONTRACT.md). **CAD-T013:** [Patterns, mirror, shell and face references](CAD_PATTERNS_SHELL_CONTRACT.md). **CAD-T012:** [Fillet/chamfer, edge references](CAD_EDGE_FEATURES_CONTRACT.md). **CAD-T011:** [Sweep/loft, general planes and references](CAD_SWEEP_LOFT_CONTRACT.md). **CAD-T010:** [Native revolve and Boolean features](CAD_NATIVE_FEATURES_CONTRACT.md). **CAD-T009:** [Feature history/native extrusion](CAD_FEATURE_HISTORY_CONTRACT.md). **CAD-T008:** [Sketch engine](CAD_SKETCH_CONTRACT.md). **CAD-T007:** [Parametric editing](CAD_PARAMETRIC_CONTRACT.md).

## Σειρά ανάγνωσης

| Σειρά | Αρχείο | Τι ορίζει |
| --- | --- | --- |
| 1 | [CAD_STATUS.md](CAD_STATUS.md) | Ενεργό scope, προηγούμενο δημοσιευμένο checkpoint, πύλες και επόμενο βήμα. |
| 2 | [CAD_PROJECT_INSTRUCTIONS.md](CAD_PROJECT_INSTRUCTIONS.md) | Κανόνες βάσης, branches, ταυτότητας, ιδιωτικών ελέγχων και παράδοσης. |
| 3 | [CAD_NEXT_STEPS.md](CAD_NEXT_STEPS.md) | Ενεργό πλάνο, τελικός στόχος, στάδια και συγκεκριμένη ουρά CAD-T001–T014. |
| 4 | [CAD_PLAN_DETAILS.md](CAD_PLAN_DETAILS.md) | Αναλυτικές απαιτήσεις, κριτήρια αποδοχής, εξαρτήσεις και πρωτόκολλο ενσωμάτωσης. |
| 4a | [CAD_KERNEL_EVALUATION.md](CAD_KERNEL_EVALUATION.md) | T002: OCCT, benchmark, custom GPU layers και συγκεκριμένο Fable review. |
| 4b | [CAD_DOCUMENT_CONTRACT.md](CAD_DOCUMENT_CONTRACT.md) | T003: schema v1, API, shaft template, checks και Fable review. |
| 4c | [CAD_WORKER_CONTRACT.md](CAD_WORKER_CONTRACT.md) | T004: revision/session, bounded scheduler, cache, cancellation, tests και Fable review. |
| 4d | [CAD_NATIVE_ADAPTER.md](CAD_NATIVE_ADAPTER.md) | T005: πραγματικό BRep, child process, native mesh, tests και Fable review. |
| 4e | [CAD_VIEWPORT_CONTRACT.md](CAD_VIEWPORT_CONTRACT.md) | T006: retained WebGL2, camera, selection, smoke/test και Fable review. |
| 4f | [CAD_PARAMETRIC_CONTRACT.md](CAD_PARAMETRIC_CONTRACT.md) | T007: transactional native edit, history, save/open and review. |
| 4g | [CAD_SKETCH_CONTRACT.md](CAD_SKETCH_CONTRACT.md) | T008: schema, constraints, rank/DoF, atomic transactions and demo. |
| 4h | [CAD_FEATURE_HISTORY_CONTRACT.md](CAD_FEATURE_HISTORY_CONTRACT.md) | T009: feature dependencies, real extrusion, regeneration, history, demo and review. |
| 4i | [CAD_NATIVE_FEATURES_CONTRACT.md](CAD_NATIVE_FEATURES_CONTRACT.md) | T010: exact revolve and Boolean operations, transitive DAG recipes, validation and GUI. |
| 4j | [CAD_SWEEP_LOFT_CONTRACT.md](CAD_SWEEP_LOFT_CONTRACT.md) | T011: general datums, curved sweep/loft, schema-3 references, native worker history, GUI and cancellation. |
| 4k | [CAD_EDGE_FEATURES_CONTRACT.md](CAD_EDGE_FEATURES_CONTRACT.md) | T012: native edge operations, naming and retained highlights. |
| 4l | [CAD_PATTERNS_SHELL_CONTRACT.md](CAD_PATTERNS_SHELL_CONTRACT.md) | T013: schema 5, connected patterns, datum mirror, inward shell, face references, native and browser tests. |
| 4m | [CAD_ASSEMBLY_CONTRACT.md](CAD_ASSEMBLY_CONTRACT.md) | T014: separate assembly schema, native definitions, rigid pose, instancing, tests and D036/optimization review. |
| 5 | [CAD_INTEGRATION_MAP.md](CAD_INTEGRATION_MAP.md) | Υπάρχων pinned κώδικας, σημεία επαφής, απόδοση, workers, persistence και playback boundaries. |
| 6 | [CAD_BASELINE.md](CAD_BASELINE.md) | SHA/tree, ακριβή αποτελέσματα/περιορισμοί ελέγχων και προέλευση των drafts. |
| 7 | [CAD_DECISIONS_01.md](CAD_DECISIONS_01.md) | Ιστορικό απαιτήσεων, προτάσεων και μεταγενέστερων αποφάσεων με σταθερά IDs. |
| 8 | [CAD_VERSIONS_01.md](CAD_VERSIONS_01.md) | Ιστορικές καταστάσεις και νεότερα checkpoints· οι παλιές καταστάσεις δεν ξαναγράφονται. |
| 9 | [CAD_SOURCES.md](CAD_SOURCES.md) | Δημόσιες πηγές, τι έχει ή δεν έχει διαβαστεί και συγκεκριμένα ιδιωτικά inputs που εκκρεμούν. |

Το [κεντρικό README](../README.md) παρουσιάζει το CAD tool και τη σημερινή φάση. Τα ενεργά έγγραφα συντηρούνται στο Git· δεν χρειάζεται να επανεμφανίζονται ως νέα uploads σε κάθε chat.

**Κανόνας D023:** η επόμενη συνομιλία βρίσκει όλη τη δημοσιεύσιμη συνέχεια στο Git. Δεν επαναλαμβάνει αναζητήσεις σε προηγούμενα chats/Library/ZIP για ήδη καταγεγραμμένο υλικό. Το CAD_STATUS και το CAD_SOURCES δηλώνουν ρητά τις πραγματικές εκκρεμότητες· λείπον ιδιωτικό input δεν αναζητείται ξανά χωρίς νέο στοιχείο και δεν δημοσιεύεται. Ζητείται μόνο η συγκεκριμένη εκκρεμής είσοδος ή ρητή απόφαση του ιδιοκτήτη.

## Ποια κατάσταση υπερισχύει

1. Οι νεότερες ρητές οδηγίες ιδιοκτήτη ορίζουν scope, βάση και άδειες.
2. Το σημερινό CAD remote HEAD και το CI του αποδεικνύουν τι έχει δημοσιευθεί/ελεγχθεί. Το approved engine SHA είναι διαφορετική έννοια.
3. CAD_STATUS και ενεργά planning docs δίνουν τη συμφωνημένη συνέχεια.
4. Οι παλιές εγγραφές S000/S001/S007 και τα ανακτημένα αρχεία 0.3 είναι ιστορικό. Φράσεις τους όπως «δεν υπάρχει CAD commit» περιγράφουν το τότε.
5. Η αρχική πρόταση Three.js έχει αποσυρθεί. Η απαίτηση είναι εξειδικευμένος renderer χωρίς Three.js, με backend υπό αξιολόγηση.

Η ανακατασκευή που δημοσιεύθηκε στο 5660e9b και η πραγματική μεταγενέστερη ανάκτηση των CAD-S007 αρχείων έχουν χωριστή προέλευση. Η ανάκτηση επιβεβαιώθηκε, αλλά δεν επανεκτελεί ιστορικά tests ούτε νομιμοποιεί να αθροιστούν παλιά/νέα αποτελέσματα.

## Για ενσωμάτωση με τον engine

Το πακέτο είναι διαθέσιμο στο Git ώστε να μπορεί να το διαβάσει και το παράλληλο project, περιλαμβανομένης της εργασίας με Claude. Το πλάνο δεν είναι εντολή merge ή αναβάθμισης βάσης.

Κατεύθυνση D025: ο κοινός engine θα αναπτυχθεί με βάση το repo 5.0.7. Το Fable θα μπορεί να ενισχύσει την εργασία βάσει των καταγεγραμμένων σημείων και ευρημάτων. Η ενδεικτική αρχιτεκτονική/θέματα προς αξιολόγηση βρίσκονται στο [CAD_PLAN_DETAILS](CAD_PLAN_DETAILS.md#ενδεικτική-αρχιτεκτονική-για-συνεργασία-και-ενίσχυση). Δεν χρειάζεται νέο αρχείο ή προηγούμενο chat.

| Βήμα | Ενέργεια |
| --- | --- |
| Καταγραφή refs | Σημείωσε ακριβές source CAD SHA, approved engine SHA και προτεινόμενο target engine SHA. Διάβασε το δικό του ενεργό handoff. |
| Έλεγχος κατάστασης | Ξεχώρισε τεκμηρίωση, υπάρχουσα υλοποίηση και μελλοντικές προτάσεις. Επανέλεγξε τις εκκρεμείς πύλες στο CAD_STATUS. |
| Έλεγχος κοινών αρχείων | Χρησιμοποίησε τον integration map. app.js/editor/dock/panels/index/style/run.py και τα API/serialization surfaces είναι σημεία σύγκρουσης. |
| Όρια συμπεριφοράς | Διατήρησε το GUI, camera path χωρίς geometry rebuild, worker/state ownership, τα παλιά circuit files και το δημόσιο API. |
| Τεκμηρίωση διαφορών | Από το εγκεκριμένο engine SHA έως το CAD HEAD, έλεγξε ολόκληρο το diff. Το root README αλλάζει στόχο μόνο σε αυτό το branch· η άδεια χρήσης δεν αλλάζει. |
| Έγκριση στόχου | Merge/main write ή αλλαγή approved base γίνεται μόνο με συγκεκριμένη εντολή ιδιοκτήτη, όχι επειδή ο άλλος engine είναι νεότερος. |
| Επαλήθευση | Κατάλληλοι τοπικοί έλεγχοι και CI στο πραγματικό τελικό SHA της ενσωμάτωσης. Αν αλλάζουν solver/netlib/parts, απαιτείται και ο πραγματικός nethash/ERR. |

Στη σημερινή εργασία προστίθεται δημόσια τεκμηρίωση και προσαρμόζεται το README. Δεν έχει μπει CAD runtime που να μπορεί να θεωρηθεί έτοιμο για merge ως λειτουργία.

## Συντήρηση και διαχείριση αρχείων

- Ενημέρωνε το αντίστοιχο ενεργό αρχείο με προσθαφαιρέσεις· μην δημιουργείς ατέρμονες παράλληλες «τελικές» εκδόσεις ή ονόματα με (1) μέσα στο Git.
- Νέα απόφαση προστίθεται στο τέλος του αποφάσεων, νέα κατάσταση στο εκδόσεων. Διόρθωση παραπέμπει στην προηγούμενη εγγραφή.
- Μην διαγράφεις ζητούμενο ιστορικό ή πηγές. Αν αρχείο πλησιάζει το όριο 25.000 tokens, συνέχισε σε νέο αριθμημένο μέρος και ενημέρωσε τον οδηγό.
- Στο τέλος επιβεβαίωσε remote SHA/CI. Για τα δημοσιευμένα CAD docs δήλωσε ότι δεν χρειάζεται νέα ανάρτηση στο project.
- Ιδιωτικά engine handoff/κανόνες/checker/inputs διατηρούνται ιδιωτικά. Για αυτά δηλώνεται καθαρά αν η προσθήκη είναι επιβεβαιωμένη ή ποιο συγκεκριμένο αρχείο χρειάζεται ακόμη.
- Μην ενσωματώνεις ιδιωτικά PDF, ονόματα τρίτων, μη δημόσια δεδομένα ή έξοδο του privacy checker σε δημόσια docs.

## Μελλοντικά, όχι υλοποίηση T001

Renderer χωρίς Three.js, παραμετρικό CAD, custom φυσικά εξαρτήματα, Python/Java/MATLAB, γενική κίνηση/robotics, AI-assisted acceleration με PINNs προς αξιολόγηση και ανεξάρτητος χρόνος προβολής με pause/step/replay αποτελούν τον στόχο/πλάνο. Η επιλογή backend/kernel, τα contracts και τα numerical/physics υποβήματα γίνονται στα αντίστοιχα στάδια, όχι στο CAD-T001.


## Active T011 handoff (27/11/2026)

T010 certified at 7341313f68bb75d688686e241d81b9e83367d128 / CI 45991092618, exact SHA, 4/4 success and dedicated native/browser PASS. T011-A repeated locally; T011 continuation on the same branch. See [CAD_SWEEP_LOFT_CONTRACT.md](CAD_SWEEP_LOFT_CONTRACT.md) for implementation, evidence and limitations. Check actual branch HEAD/CI. Do not start T012 until T011 is certified and separately authorized. D036 and both private integration gates remain unchanged.

## Historic T012

T011 certified at c7b4fe077d35d8a73c3207b3d70bd18db13fb2a4 / CI 46018201004. D040 authorizes T012. See [CAD_EDGE_FEATURES_CONTRACT](CAD_EDGE_FEATURES_CONTRACT.md) for schema 4, reference constraints, implementation, tests and Opus/Fable review. Check actual T012 HEAD/CI before any next stage.

## Historic T013

T012 certified at `9bb31d9b09dc7d3178c34ee87c0c597104de4d7e` / CI 46099782512 (4/4, dedicated native/browser PASS). D041 isolated T013, see [CAD_PATTERNS_SHELL_CONTRACT](CAD_PATTERNS_SHELL_CONTRACT.md). Check final exact-SHA T013 CI; no automatic T014, no PCL integration or main/base change. D036 and both private gates unchanged.

## Current T014

T013 certified at `a9b21155d1fa4f42d89155a004ccc36cd4398cd6` / CI 46109448535 (4/4, explicit real native/browser PASS). D042 authorizes T014 only. See [CAD_ASSEMBLY_CONTRACT](CAD_ASSEMBLY_CONTRACT.md), then verify the exact T014 remote HEAD and CI. D036 and both private gates remain unchanged; no automatic T015 or main/base/PCL integration change.
