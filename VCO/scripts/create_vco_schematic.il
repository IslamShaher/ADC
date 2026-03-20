;;; create_vco_schematic.il
;;; SKILL script to create VCO schematic cell in Cadence Virtuoso.
;;; Run in CIW: load("create_vco_schematic.il") then create_vco_schematic()
;;; 
;;; Requires: TSMC N65 PDK or equivalent (pch_25, nch_25, spiral_sym_mu_a, crtmom)
;;; Adapt LIB_PDK and device cell paths for your PDK.

procedure( create_vco_schematic()
    let( (cv lib cell view pdkLib instList)
        lib = "VCO"           ;;; your design library
        cell = "VCO_schematic"
        view = "schematic"
        pdkLib = "tsmcN65"    ;;; adapt to your PDK library name

        ;;; Create or open library and cellView
        unless( ddGetObj(lib)
            dbCreateLib(lib nil "technology" "schematic")
        )
        when( dbOpenCellViewByType(lib cell view "schematic" "w")
            printf("Cell %s/%s/schematic already exists. Open and edit manually, or delete first.\n" lib cell)
            return()
        )
        cv = dbOpenCellViewByType(lib cell view "schematic" "a")
        when( cv
            ;;; Create instances - adapt pdkLib and cell names for your PDK
            ;;; Cross-coupled PMOS pair
            dbCreateInst( cv dbOpenCellViewByType(pdkLib "pch_25" "symbol" "schematic" "r")
                "MP1" list(0:0 0) "R0"
                "l" 600n "w" 20u "m" 1 "sa" 230n "sb" 230n "sca" 0 "scb" 0 "scc" 0
            )
            dbCreateInst( cv dbOpenCellViewByType(pdkLib "pch_25" "symbol" "schematic" "r")
                "MP2" list(0:0 0) "R0"
                "l" 600n "w" 20u "m" 1 "sa" 230n "sb" 230n "sca" 0 "scb" 0 "scc" 0
            )
            ;;; Cross-coupled NMOS pair
            dbCreateInst( cv dbOpenCellViewByType(pdkLib "nch_25" "symbol" "schematic" "r")
                "MN1" list(0:0 0) "R0"
                "l" 600n "w" 10u "m" 1 "sa" 230n "sb" 230n "sca" 0 "scb" 0 "scc" 0
            )
            dbCreateInst( cv dbOpenCellViewByType(pdkLib "nch_25" "symbol" "schematic" "r")
                "MN2" list(0:0 0) "R0"
                "l" 600n "w" 10u "m" 1 "sa" 230n "sb" 230n "sca" 0 "scb" 0 "scc" 0
            )
            ;;; LC tank inductor
            dbCreateInst( cv dbOpenCellViewByType(pdkLib "spiral_sym_mu_a" "symbol" "schematic" "r")
                "L_TANK" list(0:0 0) "R0"
                "nr" 2 "rad" 70u "w" 10u "spacing" 3u "gdis" 10u
            )
            ;;; MOM caps
            dbCreateInst( cv dbOpenCellViewByType(pdkLib "crtmom" "symbol" "schematic" "r")
                "C_FIXED1" list(0:0 0) "R0" "nv" 1 "nh" 1 "w" 0.08u "s" 0.08u "mf" 1
            )
            dbCreateInst( cv dbOpenCellViewByType(pdkLib "crtmom" "symbol" "schematic" "r")
                "C_FIXED2" list(0:0 0) "R0" "nv" 1 "nh" 1 "w" 0.08u "s" 0.08u "mf" 1
            )
            ;;; Varactor caps (ideal or use rfmvar if available)
            dbCreateInst( cv dbOpenCellViewByType("analogLib" "cap" "symbol" "schematic" "r")
                "VAR1" list(0:0 0) "R0" "c" 33f
            )
            dbCreateInst( cv dbOpenCellViewByType("analogLib" "cap" "symbol" "schematic" "r")
                "VAR2" list(0:0 0) "R0" "c" 33f
            )

            ;;; Create pins
            dbCreatePin( cv dbMakePin(cv "vdd" "inputOutput") list(0:0 0) "left")
            dbCreatePin( cv dbMakePin(cv "vctrl" "inputOutput") list(0:0 0) "left")
            dbCreatePin( cv dbMakePin(cv "vcm" "inputOutput") list(0:0 0) "left")
            dbCreatePin( cv dbMakePin(cv "voutp" "inputOutput") list(0:0 0) "right")
            dbCreatePin( cv dbMakePin(cv "voutn" "inputOutput") list(0:0 0) "right")
            dbCreatePin( cv dbMakePin(cv "0" "inputOutput") list(0:0 0) "bottom")

            dbSave(cv)
            dbClose(cv)
            printf("Created %s/%s/%s. Open in Schematic Editor to place instances and wire.\n" lib cell view)
        )
    )
)
