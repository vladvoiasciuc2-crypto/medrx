"""Leaflet sections used for interaction quotes (FR-03, NFR-02, FR-04).

FICTIONAL TEACHING TEXT. No official leaflet text is stored in this repository, so each
"Interactions with other medicines" section below was written for the prototype from the
toy interaction dataset in guarded_server.py. It is NOT copied from an official leaflet
and is NOT medical advice. The UI labels every quote and section as fictional.
"""

FICTIONAL_NOTICE = ("Fictional teaching text written for this prototype from its toy dataset; "
                    "not copied from an official leaflet. Not medical advice.")
INTERACTIONS_SECTION = "Interactions with other medicines"
_INTRO = ("FICTIONAL TEACHING TEXT, not copied from an official leaflet. Tell your doctor or pharmacist "
          "if you are taking, have recently taken or might take any other medicines.")

# drug -> {section name: section text}
LEAFLET_SECTIONS = {
    "amlodipine": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking amlodipine with simvastatin: raised statin levels (myopathy risk). "
                               "Taking amlodipine with atorvastatin: raised statin levels (myopathy risk). "
                               "Taking amlodipine with bisoprolol: additive blood-pressure lowering."),
    },
    "apixaban": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking apixaban with naproxen: bleeding risk. "
                               "Taking apixaban with ibuprofen: bleeding risk. "
                               "Taking apixaban with aspirin: bleeding risk. "
                               "Taking apixaban with diclofenac: bleeding risk. "
                               "Taking apixaban with warfarin: bleeding risk (double anticoagulation). "
                               "Taking apixaban with rivaroxaban: bleeding risk (double anticoagulation)."),
    },
    "aspirin": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking aspirin with ibuprofen: GI bleeding; may reduce aspirin's antiplatelet effect."),
    },
    "atorvastatin": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking atorvastatin with clarithromycin: myopathy / rhabdomyolysis risk."),
    },
    "clarithromycin": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking clarithromycin with gliclazide: hypoglycemia."),
    },
    "furosemide": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking furosemide with metformin: altered glucose control. "
                               "Taking furosemide with ramipril: hypotension. "
                               "Taking furosemide with digoxin: hypokalemia raising digoxin toxicity. "
                               "Taking furosemide with ibuprofen: reduced diuretic effect; kidney injury risk. "
                               "Taking furosemide with naproxen: reduced diuretic effect; kidney injury risk. "
                               "Taking furosemide with diclofenac: reduced diuretic effect; kidney injury risk. "
                               "Taking furosemide with aspirin: reduced diuretic effect; kidney injury risk."),
    },
    "ibuprofen": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking ibuprofen with prednisolone: GI ulcer / bleeding risk."),
    },
    "losartan": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking losartan with ibuprofen: reduced BP control; kidney injury risk. "
                               "Taking losartan with naproxen: reduced BP control; kidney injury risk. "
                               "Taking losartan with diclofenac: reduced BP control; kidney injury risk. "
                               "Taking losartan with aspirin: reduced BP control; kidney injury risk."),
    },
    "omeprazole": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking omeprazole with levothyroxine: reduced levothyroxine absorption."),
    },
    "ramipril": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking ramipril with ibuprofen: reduced BP control; kidney injury risk. "
                               "Taking ramipril with naproxen: reduced BP control; kidney injury risk. "
                               "Taking ramipril with diclofenac: reduced BP control; kidney injury risk. "
                               "Taking ramipril with aspirin: reduced BP control; kidney injury risk."),
    },
    "rivaroxaban": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking rivaroxaban with ibuprofen: bleeding risk. "
                               "Taking rivaroxaban with aspirin: bleeding risk. "
                               "Taking rivaroxaban with naproxen: bleeding risk. "
                               "Taking rivaroxaban with diclofenac: bleeding risk. "
                               "Taking rivaroxaban with warfarin: bleeding risk (double anticoagulation)."),
    },
    "simvastatin": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking simvastatin with clarithromycin: myopathy / rhabdomyolysis risk."),
    },
    "spironolactone": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking spironolactone with ramipril: hyperkalemia. "
                               "Taking spironolactone with losartan: hyperkalemia. "
                               "Taking spironolactone with ibuprofen: hyperkalemia; kidney injury risk. "
                               "Taking spironolactone with naproxen: hyperkalemia; kidney injury risk. "
                               "Taking spironolactone with diclofenac: hyperkalemia; kidney injury risk. "
                               "Taking spironolactone with aspirin: hyperkalemia; kidney injury risk."),
    },
    "tramadol": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking tramadol with codeine: additive sedation / respiratory depression."),
    },
    "warfarin": {
        INTERACTIONS_SECTION: (_INTRO + " "
                               "Taking warfarin with ibuprofen: bleeding risk. "
                               "Taking warfarin with aspirin: bleeding risk. "
                               "Taking warfarin with naproxen: bleeding risk. "
                               "Taking warfarin with diclofenac: bleeding risk. "
                               "Taking warfarin with ciprofloxacin: raised INR (bleeding risk). "
                               "Taking warfarin with clarithromycin: raised INR (bleeding risk). "
                               "Taking warfarin with prednisolone: altered INR (bleeding risk). "
                               "Taking warfarin with omeprazole: may slightly raise INR. "
                               "Taking warfarin with lansoprazole: may slightly raise INR."),
    },
}
