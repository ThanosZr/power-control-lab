# Power & Control Lab · CAD & Custom Components

Περιβάλλον ανάπτυξης ενός πλήρους παραμετρικού CAD tool, με custom φυσικά και ηλεκτρομηχανικά εξαρτήματα, κοινή χρήση από GUI και κώδικα και σύνδεση με την προσομοίωση του Power & Control Lab.

Αυτό το branch οργανώνει την εξέλιξη του εργαλείου: από sketches και στερεά με ιστορικό, σε συναρμολογήσεις, φυσικές ιδιότητες, templates και μελλοντική προσομοίωση κίνησης. Το αναλυτικό πλάνο και οι αποφάσεις συντηρούνται στο Git ώστε να είναι διαθέσιμα και για ενσωμάτωση με το παράλληλο engine project.

**Συνέχεια χωρίς αναζήτηση παλιών αρχείων (D023):** κάθε νέα συνομιλία αρχίζει από αυτό το README, το CAD_INDEX και το CAD_STATUS του πραγματικού CAD HEAD. Όλο το δημοσιεύσιμο υλικό/refs της επόμενης εργασίας είναι στα κανονικά Git docs· δεν απαιτείται αναδρομή σε παλιά chats, ZIP ή project uploads. Τυχόν υποχρεωτικές ιδιωτικές εκκρεμότητες δηλώνονται μία φορά ρητά στο CAD_STATUS.

**CAD-T014 — Assembly Document, Instances & Rigid Transforms.** Separate assembly schema 1, existing native part feature definitions, shared geometry, independent SE(3) placements, atomic history and custom retained WebGL2 instancing. T013 certified at `a9b2115` / CI 46109448535 (4/4, dedicated native/browser PASS). T014 requires final exact-SHA CI; no PCL integration, both private gates remain open. [Contract and execution](docs/CAD_ASSEMBLY_CONTRACT.md).

## Ξεκίνα εδώ

| Αν θέλεις να δεις… | Διάβασε |
| --- | --- |
| Την τρέχουσα κατάσταση και το αμέσως επόμενο βήμα | [CAD_STATUS](docs/CAD_STATUS.md) |
| Worker/job contract, cache, ακύρωση, resource budget και Fable review | [CAD_WORKER_CONTRACT](docs/CAD_WORKER_CONTRACT.md) |
| Document API v1, shaft template, δοκιμές και Fable review | [CAD_DOCUMENT_CONTRACT](docs/CAD_DOCUMENT_CONTRACT.md) |
| Επιλογή kernel, μετρήσεις, GPU architecture και Fable optimization review | [CAD_KERNEL_EVALUATION](docs/CAD_KERNEL_EVALUATION.md) |
| Όλο το πακέτο, με σειρά ανάγνωσης και οδηγίες ενσωμάτωσης | [CAD_INDEX](docs/CAD_INDEX.md) |
| Το πλάνο προϊόντος και τα στάδια C0–C10 / CAD-T001–T014 | [CAD_NEXT_STEPS](docs/CAD_NEXT_STEPS.md) |
| Assembly document, rigid instances and shared GPU geometry | [CAD_ASSEMBLY_CONTRACT](docs/CAD_ASSEMBLY_CONTRACT.md) |
| Native patterns, mirror, shell and face references | [CAD_PATTERNS_SHELL_CONTRACT](docs/CAD_PATTERNS_SHELL_CONTRACT.md) |
| Native fillet/chamfer and edge references | [CAD_EDGE_FEATURES_CONTRACT](docs/CAD_EDGE_FEATURES_CONTRACT.md) |
| Native sweep/loft, datums, references and GUI | [CAD_SWEEP_LOFT_CONTRACT](docs/CAD_SWEEP_LOFT_CONTRACT.md) |
| Native revolve/Boolean, transitive regeneration and demo | [CAD_NATIVE_FEATURES_CONTRACT](docs/CAD_NATIVE_FEATURES_CONTRACT.md) |
| Feature history, native extrusion, regeneration και demo | [CAD_FEATURE_HISTORY_CONTRACT](docs/CAD_FEATURE_HISTORY_CONTRACT.md) |
| Sketch solver, API, GUI και έλεγχοι | [CAD_SKETCH_CONTRACT](docs/CAD_SKETCH_CONTRACT.md) |
| Αναλυτικές απαιτήσεις, εξαρτήσεις και κριτήρια αποδοχής | [CAD_PLAN_DETAILS](docs/CAD_PLAN_DETAILS.md) |
| Τους κανόνες εργασίας, Git, βάσης και επαλήθευσης | [CAD_PROJECT_INSTRUCTIONS](docs/CAD_PROJECT_INSTRUCTIONS.md) |
| Τι υπάρχει ήδη στον engine και πώς θα αξιοποιηθεί | [CAD_INTEGRATION_MAP](docs/CAD_INTEGRATION_MAP.md) |
| Ακριβή SHA, ιστορικό ελέγχων και περιορισμούς | [CAD_BASELINE](docs/CAD_BASELINE.md) |
| Αποφάσεις, εκδόσεις και πηγές | [Αποφάσεις](docs/CAD_DECISIONS_01.md) · [Εκδόσεις](docs/CAD_VERSIONS_01.md) · [Πηγές](docs/CAD_SOURCES.md) |

## Ο στόχος του tool

| Περιοχή | Προβλεπόμενη δυνατότητα |
| --- | --- |
| Παραμετρική σχεδίαση | Sketches, γεωμετρικοί περιορισμοί, διαστάσεις, στερεά και ιστορικό features, επανυπολογισμός και undo/redo. |
| Συναρμολογήσεις | Instances, τοπικά συστήματα συντεταγμένων, mates, βαθμοί ελευθερίας και ελεγχόμενη μεταβολή παραμέτρων. |
| Εξαρτήματα | Υλικά, γεωμετρία, φυσικές ιδιότητες, ορίσματα με τύπους/μονάδες/όρια, θύρες και δηλωμένη συμπεριφορά. |
| GUI και κώδικας | Κοινό versioned CAD/component API, templates και προγραμματισμός από Python/Java, με σύνδεση MATLAB. |
| Ακριβή μοντέλα και ανταλλαγή | Μετρήσεις, μάζα/αδράνεια, τεχνικές όψεις/τομές και μορφές όπως STEP/DXF/STL, με έλεγχο ανά δυνατότητα. |
| Ενσωμάτωση | Υπάρχοντα panels/docking, inspector, workers και κανάλια αποτελεσμάτων του PCL, μέσα στην ίδια αισθητική και ροή εργασίας. |
| Απόδοση | Εξειδικευμένος αποδοτικός renderer χωρίς Three.js, διατήρηση γεωμετρίας κατά camera movement, background γεωμετρία, cache και μετρημένο κοινό κόστος πόρων. |
| Μελλοντική κίνηση | Γενική κινηματική/δυναμική και robotics με συγκεκριμένα μηχανικά μοντέλα και σενάρια. |
| Μελλοντική επιτάχυνση | AI-assisted acceleration· PINNs ως υποψήφια προσέγγιση προς αξιολόγηση, με έλεγχο σφάλματος και αναφορά σε επαληθευμένο λύτη. |
| Μελλοντική αναπαραγωγή | Ανεξάρτητοι χρόνοι προσομοίωσης και προβολής, χρονικό zoom, pause/step/replay και συγχρονισμένα αποτελέσματα. |

Ο πίνακας ορίζει το πλάνο προϊόντος. Επιλέχθηκε υβριδική αρχιτεκτονική: δικός μας document/compute/rendering engine, OCCT exact BRep με αρχικό build123d adapter και OCP/native escape path. Οι GPU backends και τα δύσκολα συμβόλαια απαιτούν χωριστό validation.

## Branch και βάση αναφοράς

| Στοιχείο | Τιμή |
| --- | --- |
| CAD branch | lab-cad-0.14.0-assemblies |
| Έκδοση εγγράφων | 0.18 |
| Εγκεκριμένος engine | 5.0.7 |
| Αμετάβλητο source SHA | dab82e5ff2e6da4bde09e4a38aab32edfffe6d51 |
| Κατάσταση CAD | T014 isolated assembly/instances · final CI required |
| Κανονικές πηγές πλάνου | docs/CAD_*.md αυτού του branch |

Κάθε νέα έκδοση CAD ξεκινά σε νέο lab-cad-<έκδοση>-<θέμα> branch. Τα ενδιάμεσα commits της ίδιας έκδοσης μένουν στο ίδιο branch. Η νεότερη main ή έκδοση engine δεν γίνεται αυτόματα βάση CAD.

Για εκκίνηση του υπάρχοντος engine αναφοράς:

~~~sh
git clone --branch lab-cad-0.14.0-assemblies https://github.com/ThanosZr/power-control-lab.git
cd power-control-lab
python -m pip install -r requirements.txt
python run.py
~~~

Χρησιμοποίησε συμβατό περιβάλλον Python όπως ορίζεται στο baseline/CI. Σήμερα αυτή η εκτέλεση ανοίγει το υφιστάμενο περιβάλλον του engine. Η CAD λειτουργία θα προστίθεται σταδιακά με τα κριτήρια του πλάνου.

## Έλεγχοι και ενσωμάτωση

Οι κατάλληλοι τοπικοί έλεγχοι και το επιτυχές GitHub CI πρέπει να αντιστοιχούν στο ίδιο τελικό δημοσιευμένο SHA. Η ανακατασκευή τεκμηρίωσης, η ανάκτηση των πραγματικών CAD-S007 drafts και οι διαφορετικές εκτελέσεις ελέγχων καταγράφονται ξεχωριστά στο baseline.

Κατόπιν D024, D026, D028–D030, τα ενεργά ιδιωτικά engine handoff docs και η πραγματική διαδικασία απορρήτου με τα inputs τους παραμένουν υποχρεωτικές πύλες πριν από υλοποίηση/ενσωμάτωση CAD στο PCL. Τα T002–T007 είναι απομονωμένα prototypes. Για T007 δες το [parametric editor](docs/CAD_PARAMETRIC_CONTRACT.md). Δεν έχουν εκτελεστεί οι ιδιωτικοί έλεγχοι και δεν δημοσιεύονται ιδιωτικά inputs. Για το 3D demo: `python -m http.server 8766 --bind 127.0.0.1` από το repository root και άνοιγμα `http://127.0.0.1:8766/experiments/cad_t006/`. Δεν χρειάζεται εγκατάσταση Three.js, OCCT ή Python packages για την προβολή του bundled sample.

Ο engine θα εξελιχθεί από το εγκεκριμένο repo 5.0.7 με τον ιδιοκτήτη· το Fable μπορεί να ενισχύσει την εξέλιξη στα θέματα που θα έχουν καταγραφεί. Δες την [ενδεικτική αρχιτεκτονική και ανοιχτά ερωτήματα](docs/CAD_PLAN_DETAILS.md#ενδεικτική-αρχιτεκτονική-για-συνεργασία-και-ενίσχυση). Δεν αποτελεί υλοποίηση, επιλογή backend ή αλλαγή βάσης.

Οδηγίες για όποιον κάνει μελλοντική ενσωμάτωση: [CAD_INDEX](docs/CAD_INDEX.md#για-ενσωμάτωση-με-τον-engine) και [CAD_PLAN_DETAILS](docs/CAD_PLAN_DETAILS.md). Η αλλαγή main ή βάσης απαιτεί συγκεκριμένη εντολή ιδιοκτήτη.

## Τεκμηρίωση engine αναφοράς

Ο υπάρχων engine διατηρεί τα [ARCHITECTURE](docs/ARCHITECTURE.md), [GUIDE](docs/GUIDE.md), [API](docs/API.md), [ADDONS](docs/ADDONS.md), [ROADMAP](docs/ROADMAP.md) και [VERIFICATION](docs/VERIFICATION.md).

Το [αρχικό README της εγκεκριμένης 5.0.7](https://github.com/ThanosZr/power-control-lab/blob/dab82e5ff2e6da4bde09e4a38aab32edfffe6d51/README.md) παραμένει διαθέσιμο για την πλήρη περιγραφή και τις οδηγίες του engine. Το παρόν README περιγράφει τον στόχο και την κατάσταση του CAD branch.

## Άδεια χρήσης

[PolyForm Noncommercial 1.0.0](LICENSE) · © 2026 Thanos Zr. Για εμπορική χρήση απαιτείται χωριστή άδεια του δημιουργού. Η άδεια και το Required Notice διατηρούνται με το λογισμικό.


### CAD 0.11.0 development checkpoint

T011-A rechecked in Work Mode; the continuation implements schema-3 feature history and real GUI/native workers. Run `python -m experiments.cad_t011.server`, open the printed URL. See [T011 contract](docs/CAD_SWEEP_LOFT_CONTRACT.md). T011 certified at CI 46018201004.

### CAD 0.12.0 development checkpoint

Run `python -m experiments.cad_t012.server` and open the printed URL. Choose the source solid to preview selected native edges. See [T012 contract](docs/CAD_EDGE_FEATURES_CONTRACT.md). T012 certified at CI 46099782512.

### CAD 0.13.0 development checkpoint

Run `python -m experiments.cad_t013.server` and open the printed URL. Inspect/edit the connected linear or circular pattern, datum mirror, and inward shell with selected native face(s). See [T013 contract](docs/CAD_PATTERNS_SHELL_CONTRACT.md). T013 certified at CI 46109448535.

### CAD 0.14.0 development checkpoint

Run `python -m experiments.cad_t014.server` and open the printed URL. Add, duplicate, select, rotate, translate or rebind occurrences of native part definitions; editing a definition updates all references. See [T014 contract](docs/CAD_ASSEMBLY_CONTRACT.md) and [active status](docs/CAD_STATUS.md) for geometric and resource limits, local/CI procedure and Opus/Fable review. No mates, motion solver or PCL integration yet.
