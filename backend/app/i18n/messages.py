"""Message templates in English and Spanish (see app/i18n/__init__.py).

Placeholders use Python's str.format names: {file}, {count}. Every key must exist in
both languages with the same placeholders (tests/test_i18n.py checks this).
The English text is what the rules wrote before translation existed, word for word.
"""

EN: dict[str, str] = {
    # -------------------------------------------------- place labels
    "place.page": "page {n}",
    "place.row": "row {n}",
    "place.label": "{file} · {where}",
    # -------------------------------------------------- severities and review states
    "sev.high": "high",
    "sev.medium": "medium",
    "sev.low": "low",
    "sev.info": "info",
    # -------------------------------------------------- case summary (narrative template)
    "nar.rules_ran": "Rules {rules} were run on this evidence; {open}",
    "nar.open_one": "1 flag is open.",
    "nar.open_many": "{n} flags are open.",
    "nar.not_analyzed": "The case has not been analysed yet, so no rules have been run.",
    "nar.claim": "{who} ({source}, {label}) states the {claim} is {shown}.",
    "nar.source.document": "document",
    "nar.source.master": "master data",
    "nar.printed_as": '{value} (printed as "{printed}")',
    "nar.claim.declared_origin": "declared origin",
    "nar.claim.preferential_origin": "preferential origin",
    "nar.claim.preferential_origin_under": "preferential origin ({agreement})",
    "nar.claim.manufacturing_country": "manufacturing site country",
    "nar.claim.manufacturer": "manufacturer",
    "nar.claim.ship_from_country": "ship-from country",
    "nar.claim.hq_country": "head-office country",
    "nar.claim.operating_country": "operating country",
    "nar.review.unreviewed": "not yet reviewed",
    "nar.review.accepted": "accepted by a reviewer",
    "nar.review.dismissed": "dismissed by a reviewer",
    "nar.review.needs_info": "reviewer asked for more information",
    "nar.flag_headline": "Flag {rule} ({severity}, {review}): {title}.",
    "nar.flag_text": "{headline} {explanation}",
    "nar.one_source": "One source gives the {claim}: {value}.",
    "nar.two_sources": "Both sources give the same {claim}: {value}.",
    "nar.all_sources": "All {n} sources give the same {claim}: {value}.",
    "nar.count_one": "{value} (1 source)",
    "nar.count_many": "{value} ({n} sources)",
    "nar.disagree": "Sources disagree on the {claim}: {parts}.",
    "nar.more_flags": "{n} more open flags are listed on the dashboard.",
    "nar.no_source": "No source states the {claim}.",
    "nar.caveat": (
        "This summary only reports what the sources say; it is not a legal origin "
        "determination. Only a reviewer's decision can establish origin."
    ),
    # -------------------------------------------------- evidence notes
    "ev.no_origin_statement": "no origin statement found",
    "ev.no_documents": "no documents in the case",
    "ev.printed": " (printed “{shown}”)",
    "ev.claim.declares_origin": "{who} declares origin {value}{printed}",
    "ev.claim.records_origin": "{who} records origin {value}{printed}",
    "ev.claim.records_hq": "{who} records the supplier's head office in {value}{printed}",
    "ev.claim.names_manufacturer": "{who} names manufacturer {value}{printed}",
    "ev.claim.names_site": "{who} names a manufacturing site in {value}{printed}",
    "ev.claim.ships_from": "{who} ships from {value}{printed}",
    "ev.claim.declares_pref_origin": (
        "{who} declares preferential origin {value}{agreement}{printed}"
    ),
    "ev.under": " ({agreement})",
    "ev.part_number": "part number “{part}”",
    "ev.product_record": "product {sku} record",
    "ev.valid_until": "valid until {valid_to}",
    "ev.valid_from": "valid from {valid_from}",
    "ev.invoice_dated": "invoice dated {issued}",
    "ev.dated": "dated {issued}",
    "ev.no_bom_lines": "no BOM lines found",
    "ev.bom_line_missing": "line {line}: {missing}",
    "ev.read_as": "read as {value}",
    "ev.not_understood": "not understood",
    # BOM gaps, as listed in an evidence note ("no origin, no quantity")
    "bom.no.component": "no component",
    "bom.no.part": "no part",
    "bom.no.quantity": "no quantity",
    "bom.no.origin": "no origin",
    # Field names R009 can mention
    "field.declared_origin": "declared origin",
    "field.ship_from_country": "ship from country",
    "field.manufacturing_country": "manufacturing country",
    "field.manufacturer_name": "manufacturer name",
    "field.part_number": "part number",
    "field.document_date": "document date",
    "field.valid_to": "valid to",
    "field.valid_from": "valid from",
    "field.bom_line": "bom line",
    "field.origin_kind": "origin type",
    "field.preference_agreement": "preferential agreement",
    # -------------------------------------------------- extraction notes (doc_extract)
    "ext.after_label": 'Found after the label "{label}:".',
    "ext.no_name": '"{label}:" is followed by no usable name.',
    "ext.name": 'Found after the label "{label}:". Normalised for matching.',
    "ext.identifier": (
        'Found after the label "{label}:". Spaces, dots and dashes removed for matching.'
    ),
    "ext.country_unknown": '"{raw}" after "{label}:" is not a country name we know.',
    "ext.country": 'Found after the label "{label}:" and converted to ISO code.',
    "ext.place_unknown": 'No known country at the end of "{raw}" after "{label}:".',
    "ext.place_last": 'Country taken from the last part of the place after "{label}:".',
    "ext.date_unknown": '"{raw}" after "{label}:" is not a date we can read.',
    "ext.date_ambiguous": (
        '"{raw}" could be day/month or month/day. Read as day/month ({iso}); please check.'
    ),
    "ext.date": 'Found after the label "{label}:" and converted to an ISO date.',
    "ext.bom_origin_unknown": 'BOM line read, but origin "{origin}" is not a country we know.',
    "ext.bom": "BOM line read by its column layout.{missing}",
    "ext.bom_missing": " Not filled in: {fields}.",
    "ext.eu_preferential": (
        'Found after "{label}:". "EU" is only used for preferential origin, and this line says so.'
    ),
    "ext.eu_document_preferential": (
        'Found after "{label}:". "EU" is accepted because the document states preferential '
        "origin (origin type)."
    ),
    "ext.eu_not_preferential": (
        '"EU" after "{label}:" is not a country. It is only valid as preferential origin, and '
        "the document does not say it is. Correct it to a country, or check the origin type."
    ),
    "ext.origin_kind": 'Found after the label "{label}:".',
    "ext.origin_kind_unknown": (
        '"{raw}" after "{label}:" is not an origin type we know (preferential / non-preferential).'
    ),
    "bom.field.component": "component",
    "bom.field.part": "part",
    "bom.field.quantity": "quantity",
    "bom.field.origin": "origin",
    # -------------------------------------------------- R001
    "r001.title": "No document declares an origin",
    "r001.explanation": (
        "None of the {count} document(s) in this case states a country of origin for the product."
    ),
    # -------------------------------------------------- R002
    "r002.title": "Documents declare different origins: {values}",
    "r002.explanation": (
        "{statements} origin statements in the documents name {count} different countries "
        "({values}). At most one can be right for the same product."
    ),
    "r002.explanation_preferential": (
        "{statements} preferential origin statements under {agreement} name {count} different "
        "origins ({values}). At most one can be right for the same product under that agreement."
    ),
    "r002.no_agreement": "an agreement that is not named",
    # -------------------------------------------------- R003
    "r003.title": "Recorded origin {origin} may just be the supplier's HQ country",
    "r003.explanation": (
        "Your product record says origin {origin}, which is also the supplier's head-office "
        "country, and no evidence shows manufacturing in {origin}.{others} A head office is "
        "not where goods are made."
    ),
    "r003.others": " The documents declare {values} instead.",
    # -------------------------------------------------- R004
    "r004.title": "Documents disagree on who the manufacturer is",
    "r004.reason.many": "The documents name {count} different manufacturers.",
    "r004.reason.supplier": (
        "The case supplier is recorded as the manufacturer, but a document names another company."
    ),
    "r004.explanation": (
        "{reason} One of them may be a trader or intermediary, not the company that makes "
        "the goods."
    ),
    # -------------------------------------------------- R005
    "r005.title": "Part number {part} is not one of {sku}'s",
    "r005.explanation": (
        "{file} refers to part “{part}”, which matches none of the identifiers of product "
        "{sku}; {match}. The document may be about a different variant."
    ),
    "r005.match.confirmed": "a person confirmed it refers to this product anyway",
    "r005.match.pending": "a possible match is waiting for a decision",
    "r005.match.rejected": "the possible match was rejected",
    "r005.match.none": "no possible match was found",
    # -------------------------------------------------- R006
    "r006.not_covering.title": "{file} does not cover the invoice of {dates}",
    "r006.not_covering.explanation": (
        "The document is valid from {start} to {end}. The invoice dated {dates} "
        "({invoices}) falls outside that period, and no other origin document in the case "
        "covers it. The invoice date stands in for the import date; check which declaration "
        "covered the shipment."
    ),
    "r006.expired.title": "{file} expired on {valid_to}",
    "r006.expired.explanation": (
        "The document is valid until {valid_to}, before the case check date {check_date}."
    ),
    "r006.stale.title": "{file} is {age} months old",
    "r006.stale.explanation": (
        "The document is dated {issued}, {age} months before the check date, and prints no "
        "end date; documents of this type older than {max_age} months count as stale."
    ),
    # -------------------------------------------------- R007
    "r007.empty.title": "{file} has no readable lines",
    "r007.empty.explanation": "The bill of materials lists no component lines.",
    "r007.title": "{file}: {incomplete} of {lines} lines incomplete",
    "r007.explanation": (
        "{incomplete} BOM line(s) leave something blank; {no_origin} without a component "
        "origin. Without component origins the origin of the finished product cannot be "
        "checked."
    ),
    # -------------------------------------------------- R008
    "r008.title": "Ships from {ship} but declared origin is {origin}",
    "r008.explanation": (
        "The goods ship from {ship}, while the documents declare origin {origin}, and no "
        "document names a manufacturing site. This is normal for goods in transit or sold "
        "through a trader, but where the goods are made is not shown."
    ),
    # -------------------------------------------------- R009
    "r009.title": "Check “{raw}” ({field})",
    "r009.explanation": (
        "The value “{raw}” in {file} was read with confidence {confidence} (below "
        "{threshold}) and nobody has checked it yet. Rules that use it may be wrong until "
        "it is reviewed."
    ),
    # -------------------------------------------------- R010
    "r010.title": "Your records say origin {origin}; the documents say {values}",
    "r010.explanation": (
        "Your product record says origin {origin}, but none of the {statements} origin "
        "statements in the documents says {origin} (they say {values}). Either your data "
        "is out of date or wrong, or the documents are: a person has to find out which."
    ),
    # -------------------------------------------------- R011
    "r011.title": "Made in {sites}, but the declared origin is {origin}",
    "r011.explanation": (
        "A document names a manufacturing site in {sites}, while the documents declare origin "
        "{origin}, and no site in {origin} is known. This can be correct: origin is usually "
        "where the last substantial processing happens, which may not be the site named, or "
        "the site may make only a part. But it must be explained. OriginIQ does not decide "
        "which is right."
    ),
    # -------------------------------------------------- printable report
    "rep.oneline": (
        "Not a legal origin determination: this report shows what the sources state and "
        "what the rules found. Only a reviewer's decision establishes origin."
    ),
    "rep.sec.snapshot": "Snapshot",
    "rep.sec.actions": "Actions",
    "rep.sec.matrix": "What the sources say (not a decision)",
    "rep.sec.rule_results": "Rules and their results",
    "rep.sec.appendix": "Technical appendix",
    "rep.appendix.note": (
        "How the findings were produced: the summary text, case facts, every statement "
        "with its source, the files and the full audit trail."
    ),
    "rep.src.your_records": "your master data ({label})",
    "rep.act.asked": "supplier asked on {date}",
    "rep.act.not_asked": "not asked yet",
    "rep.who.the_supplier": "The supplier",
    "rep.who.supplier": "Supplier: {name}",
    "rep.who.master": "Your master data team (internal)",
    "rep.who.you": "You: check the reading in the document",
    "rep.state.add_documents": "Open: no documents in the case yet",
    "rep.state.review_fields": (
        "Open: readings from the documents and name matches still to be checked"
    ),
    "rep.state.analyse": "Open: needs an analysis run (something changed since the last one)",
    "rep.state.review_flags": "Open: {n} flag(s) not reviewed yet",
    "rep.state.waiting_for_info": "Open: waiting for {who} to answer ({rules}), {asked}",
    "rep.state.report": "Every flag has a decision; no analyst's conclusion recorded yet",
    "rep.state.concluded": "Ready for the file: conclusion recorded by {who} on {date}",
    "rep.state.archived": "(archived)",
    "rep.risk.not_analyzed": "Not known: the case has not been analysed",
    "rep.risk.none": "No open flags",
    "rep.risk.level": "{sev}, from the highest open flag: {rule} {title}",
    "rep.snap.status": "Status",
    "rep.snap.risk": "Risk level",
    "rep.snap.how": (
        "Risk level = the severity of the most serious open flag (a fixed rule, no "
        "score). The lines above are fixed templates filled with the case data; they cite "
        "their sources."
    ),
    "rep.snap.value_sources": "{value} according to {sources}",
    "rep.snap.origin_none": "No source states a declared origin.",
    "rep.snap.origin_conflict": "Sources disagree on the declared origin: {parts}.",
    "rep.snap.origin_one": (
        "Only one source states a declared origin: {value} according to {sources}."
    ),
    "rep.snap.origin_agree": "All {n} sources that state a declared origin agree: {parts}.",
    "rep.snap.other_conflicts": "Sources also disagree on: {names}.",
    "rep.snap.no_other_conflicts": "No other question is in conflict between the sources.",
    "rep.snap.flags": "{n} open flag(s), {u} not reviewed yet: see Actions.",
    "rep.snap.no_flags": "No open flags in the current evidence.",
    "rep.snap.concl": "Analyst's conclusion ({who}, {date}): {country}, {kind}.",
    "rep.snap.no_concl": "No analyst's conclusion recorded: the origin is not established.",
    "rep.act.r005": (
        "No cross-reference document: {doc} shows part number {part}, which is none of "
        "your identifiers for this product ({ours})"
    ),
    "rep.act.r005_action": (
        "Ask for a cross-reference (equivalence) table that links their part number to yours."
    ),
    "rep.act.normalised": "Compared after normalising: {ids}",
    "rep.act.missing": "No {type} in the case",
    "rep.act.impact_bom": "Recommended, depends on use: needed for preferential origin",
    "rep.act.impact_rec": "Recommended, depends on use",
    "rep.act.impact_needed": "Needed to compare the sources",
    "rep.act.request_rec": "Request it if this product's use needs it.",
    "rep.act.request": "Request it.",
    "rep.act.missing_state": "Missing",
    "rep.th.gap": "Gap",
    "rep.th.impact": "Impact",
    "rep.th.action": "Action",
    "rep.th.ask": "Who to ask",
    "rep.th.state": "Status",
    "rep.th.question": "Question",
    "rep.th.stated": "Stated value and source",
    "rep.th.result": "Result",
    "rep.actions.none": "Nothing to ask: no open flags and no missing evidence.",
    "rep.actions.other": "Other open points",
    "rep.matrix.note": (
        "Each line is what a source states, not a decision. Only the analyst's conclusion "
        "can establish origin."
    ),
    "rep.matrix.agree": "agree",
    "rep.matrix.conflict": "conflict",
    "rep.matrix.one": "one source",
    "rep.matrix.none": "no source",
    "rep.rr.not_run": "Not run (no analysis yet)",
    "rep.rr.not_fired": "Not fired",
    "rep.rr.open": "Open ({n}): {states}",
    "rep.rr.resolved": "Resolved ({n}): {why}",
    "rep.flag.current": "Current decision",
    "rep.flag.earlier": "{n} earlier decision(s) (all kept in the audit trail)",
    "rep.demo": "Demo data — all companies, products and documents are fictional.",
    "rep.caveat": (
        "Reviewer caveat: this report organises what the sources say and what the rules "
        "found. It is not a legal country-of-origin determination, a tariff "
        "classification or legal advice. Only a reviewer's decision can establish "
        "origin."
    ),
    "rep.print_hint": "To make a PDF, use your browser's Print → Save as PDF.",
    "rep.not_analyzed": "The case has not been analysed yet: no claims or flags exist.",
    "rep.no_subject": "not set",
    "rep.never": "never",
    "rep.none": "none",
    "rep.title": "{app} origin evidence review · {case}",
    "rep.header": "{app} · Origin evidence review",
    "rep.sec.summary": "Summary text",
    "rep.sec.conclusion": "Analyst's conclusion",
    "rep.sec.facts": "Case facts",
    "rep.sec.dashboard": "Case dashboard",
    "rep.sec.flags": "Flags",
    "rep.sec.claims": "Origin statements in detail",
    "rep.sec.gaps": "Gaps and open questions",
    "rep.sec.sources": "Sources",
    "rep.sec.rules": "Rules run",
    "rep.sec.history": "Audit trail",
    "rep.gaps.none": "No gaps recorded.",
    "rep.fact.supplier": "Supplier",
    "rep.fact.product": "Product",
    "rep.fact.status": "Case status",
    "rep.fact.check_date": "Check date",
    "rep.fact.analyzed": "Last analysed",
    "rep.fact.documents": "Documents",
    "rep.fact.claims": "Statements (claims)",
    "rep.fact.open_flags": "Open flags",
    "rep.fact.generated": "Report generated",
    "rep.src.llm": "Written by AI ({provider}, {model}) and checked against the evidence",
    "rep.src.template": "Written without AI (fixed template)",
    "rep.src.when": "{source} on {when} UTC by {who}.",
    "rep.src.fresh": "Written without AI (fixed template) for this report.",
    "rep.src.stale": (
        "The stored case summary is older than the latest analysis, so it was not used."
    ),
    "rep.h.cited": "Cited evidence",
    "rep.th.id": "Id",
    "rep.th.says": "What it says",
    "rep.th.source": "Source",
    "rep.th.view": "View",
    "rep.th.status": "Status",
    "rep.th.based_on": "Based on",
    "rep.th.value": "Value",
    "rep.th.stated_by": "Stated by",
    "rep.th.source_evidence": "Source and evidence",
    "rep.th.file": "File",
    "rep.th.type": "Type",
    "rep.th.pages": "Pages",
    "rep.th.fields": "Fields read",
    "rep.th.sha": "SHA-256",
    "rep.th.rule": "Rule",
    "rep.th.version": "Version",
    "rep.th.name": "Name",
    "rep.th.fires": "Fires when",
    "rep.th.when": "When (UTC)",
    "rep.th.what": "What",
    "rep.th.who": "Who",
    "rep.th.details": "Details",
    "rep.gap.missing_types": "Evidence types not in the case: {names}.",
    "rep.claims.set_aside_title": "Lines about other products (not used)",
    "rep.claims.set_aside_note": (
        "These documents list several part numbers. Only the lines under this case's "
        "product are used above; these lines are about other part numbers."
    ),
    "rep.claims.set_aside_line": '{label} "{raw}" under part number {part} in {doc}',
    "rep.gap.unreadable": (
        '{label} "{raw}" in {doc} could not be read; a reviewer must correct it before '
        "it counts as evidence."
    ),
    "rep.gap.pending_matches": "{n} supplier/product match(es) wait for a reviewer's decision.",
    "rep.gap.unmatched": '"{raw}" in {doc} matches no record in your data.',
    "rep.gap.needs_info": "A reviewer asked for more information on flag {rule}: {title}.",
    "rep.gap.unreviewed": "{n} open flag(s) have not been reviewed yet.",
    "rep.dimline.completeness": "Have: {have}. Missing: {miss}.",
    "rep.dimline.no_conflicts": "No open conflict flags.",
    "rep.dimline.conflicts": "{n} open conflict flag(s): {rules}.",
    "rep.dimline.identity": "Level: {level}; confirmed {confirmed}, pending {pending}.",
    "rep.dimline.freshness": "Checked on {date}. {parts}.",
    "rep.dimline.no_origin_docs": "no origin documents",
    "rep.dimline.origin": "Declared in documents: {declared}. Recorded in your data: {recorded}.",
    "rep.flag.review": "{rule_name} · Review: {review}",
    "rep.flag.action": "Suggested action:",
    "rep.flag.inputs": "Values the rule used: {inputs}",
    "rep.flag.unconfirmed": (
        "Depends on a reading nobody has confirmed yet: {items}. Confirm or correct it "
        "in the document before relying on this flag."
    ),
    "rep.flag.unconfirmed_item": (
        "“{raw}” ({field}, read as {read_as}, confidence {confidence}, {label})"
    ),
    "rep.flag.evidence": "Evidence",
    "rep.flag.decisions": "Decisions",
    "rep.flag.decision_by": "{decision} by {who}, {when} UTC",
    "rep.flags.none": "No rule found a problem in the current evidence.",
    "rep.flags.resolved": "Resolved",
    "rep.claim.printed": "(printed “{value}”)",
    "rep.claim.mine": "(your records)",
    "rep.claims.none": "No statements found.",
    "rep.claims.disagree": "sources disagree",
    "rep.claims.no_source": "No source states this.",
    "rep.src.documents": "Documents",
    "rep.src.fields": "{n} ({pending} pending review)",
    "rep.src.master": "Your master data",
    "rep.src.no_master": "No master-data statements used.",
    "rep.claim.hq_country": "Head office",
    "rep.claim.operating_country": "Operating site",
    "rep.claim.ship_from_country": "Country of dispatch (ship-from)",
    "rep.claim.manufacturing_country": "Manufacturing site",
    "rep.claim.declared_origin": "Declared origin",
    "rep.claim.manufacturer": "Manufacturer",
    "rep.dim.evidence_completeness": "Evidence completeness",
    "rep.dim.data_consistency": "Data consistency",
    "rep.dim.supplier_identity": "Supplier identity",
    "rep.dim.document_freshness": "Document freshness",
    "rep.dim.origin_conflict": "Origin statements",
    "rep.dimstatus.good": "OK",
    "rep.dimstatus.warn": "Check",
    "rep.dimstatus.bad": "Problem",
    "rep.dimstatus.unknown": "No data",
    "rep.review.unreviewed": "Not reviewed",
    "rep.review.accepted": "Accepted",
    "rep.review.dismissed": "Dismissed",
    "rep.review.needs_info": "Needs info",
    "rep.decision.accept": "Accepted",
    "rep.decision.dismiss": "Dismissed",
    "rep.decision.needs_info": "Needs info",
    "rep.decision.reopened": "Reopened (the values changed since this decision)",
    "rep.decision.values_then": "values then: {inputs}",
    "rep.resolved.data_changed": "the data changed (a value was corrected or updated)",
    "rep.resolved.document_removed": "a document in its evidence was removed from the case",
    "rep.resolved.rule_disabled": "the rule was switched off (the problem may still be there)",
    "rep.resolved.rule_changed": "the rule's logic changed (new version)",
    "rep.resolved.unknown": "reason not recorded (resolved before reasons were kept)",
    "rep.evtype.origin_document": "declaration or certificate",
    "rep.evtype.invoice": "invoice",
    "rep.evtype.tech_sheet": "technical sheet",
    "rep.evtype.bom": "bill of materials",
    "rep.evtype.manufacturer": "manufacturer named",
    "rep.field.declared_origin": "Declared origin",
    "rep.field.manufacturing_country": "Manufacturing site",
    "rep.field.ship_from_country": "Ship-from",
    "rep.field.supplier_name": "Supplier name",
    "rep.field.manufacturer_name": "Manufacturer",
    "rep.field.part_number": "Part number",
    "rep.field.document_date": "Document date",
    "rep.field.valid_to": "Valid until",
    "rep.event.case.created": "Case created",
    "rep.event.document.attached": "Document attached",
    "rep.event.document.detached": "Document detached",
    "rep.event.case.analyzed": "Case analysed",
    "rep.event.match.confirm": "Match confirmed",
    "rep.event.match.reject": "Match rejected",
    "rep.event.flag.accept": "Flag accepted",
    "rep.event.flag.dismiss": "Flag dismissed",
    "rep.event.flag.needs_info": "Flag: needs info",
    "rep.event.flag.info_requested": "Supplier asked about a flag",
    "rep.event.narrative.generated": "Summary written",
    "rep.event.flag.reopened": "Flag reopened (values changed)",
    "rep.event.case.conclusion": "Analyst's conclusion recorded",
    "rep.gap.no_conclusion": "No analyst's conclusion recorded yet.",
    "rep.gap.conclusion_expired": "The analyst's conclusion expired on {date}: review it again.",
    "rep.gap.conclusion_evidence_gone": (
        "Some evidence behind the analyst's conclusion is no longer in the case: review it again."
    ),
    "rep.concl.none": "No conclusion recorded yet. Only a person can record one.",
    "rep.concl.by_person": (
        "Recorded by {who} on {when} UTC. This is the analyst's "
        "conclusion; {app} did not determine it."
    ),
    "rep.concl.country": "Country of origin",
    "rep.concl.kind": "Kind of origin",
    "rep.concl.framework": "Agreement",
    "rep.concl.jurisdiction": "Jurisdiction",
    "rep.concl.valid_until": "Valid until",
    "rep.concl.no_end": "no end date given",
    "rep.concl.expired": "expired",
    "rep.concl.note": "Note",
    "rep.concl.evidence": "Based on this evidence",
    "rep.concl.gone": "no longer in the case after a later analysis",
    "rep.concl.open_high": "High-severity flags open when it was recorded: {flags}",
    "rep.concl.earlier": "Earlier conclusions",
    "rep.concl.earlier_line": "{country} ({kind}) by {who}, {when} UTC",
    "rep.kind.non_preferential": "Non-preferential",
    "rep.kind.preferential": "Preferential",
    "rep.kind.not_stated": "kind not stated",
    "rep.claims.kinds_note": (
        "Preferential origin (under a trade agreement) and non-preferential origin (where the "
        "goods are made) are different questions. Only statements of the same kind are compared; "
        "a statement that does not say its kind is compared with non-preferential ones."
    ),
    "rep.rel.supports": "supports",
    "rep.rel.contradicts": "contradicts",
    "rep.rel.context": "context",
    "rep.fresh.current": "current",
    "rep.fresh.not_covering": "does not cover an invoice date",
    "rep.fresh.stale": "stale",
    "rep.fresh.expired": "expired",
    "rep.fresh.undated": "undated",
    "rep.level.person": "person",
    "rep.level.exact": "exact",
    "rep.level.candidate": "candidate",
    "rep.level.unresolved": "unresolved",
    "rep.level.no_supplier": "no_supplier",
    "rep.status.open": "open",
    "rep.status.in_review": "in_review",
    "rep.status.needs_info": "needs_info",
    "rep.status.closed": "closed",
    "rep.doctype.invoice": "invoice",
    "rep.doctype.origin_declaration": "origin_declaration",
    "rep.doctype.origin_certificate": "origin_certificate",
    "rep.doctype.tech_sheet": "tech_sheet",
    "rep.doctype.bom": "bom",
    "rep.doctype.packing_list": "packing_list",
    "rep.doctype.other": "other",
    # -------------------------------------------------- document types (checklist, D-043)
    "doc.invoice": "Commercial invoice",
    "doc.origin_declaration": "Supplier declaration of origin",
    "doc.origin_certificate": "Certificate of origin",
    "doc.tech_sheet": "Technical data sheet",
    "doc.bom": "Bill of materials",
    "doc.packing_list": "Packing list",
    "doc.other": "Other document",
    # -------------------------------------------------- chase email draft (Stage 9.2)
    "chase.subject": "Documents needed from {supplier}",
    "chase.greeting": "Hello {supplier} team,",
    "chase.intro": "We are updating our supplier records. Please send us the following:",
    "chase.line": "- {doc} for {product}: {reason}.",
    "chase.line_all": "- {doc} covering all products you supply to us: {reason}.",
    "chase.reason.missing": "we do not have one on file",
    "chase.reason.expired": "the copy we have expired on {date}",
    "chase.reason.due_soon": "the copy we have expires on {date}",
    "chase.dates": (
        "Please make sure each document shows the date it was issued and the date "
        "it is valid until."
    ),
    "chase.thanks": "Thank you,",
    "chase.signature": "[Your name]",
    # Lines for open "needs more information" flags (D-057), one fixed template per rule,
    # filled only with values the rule stored on the flag and the case's product.
    "chase.subject_info": "Information needed from {supplier}",
    "chase.intro_info": (
        "We are checking the origin of the products you supply to us. Please help us with "
        "the following:"
    ),
    "chase.info_intro": "We also need more information on the following:",
    "req.no_product": "our product",
    "req.the_document": "the document",
    "req.R001": (
        "- For {product}: please send a document that states the country of origin, such as "
        "a supplier's declaration or a certificate of origin."
    ),
    "req.R002": (
        "- For {product}: your documents state different origins ({values}). Please confirm "
        "which origin is correct and send a document that supports it."
    ),
    "req.R003": (
        "- For {product}: please confirm the country where the product is manufactured and "
        "the address of the manufacturing site."
    ),
    "req.R004": (
        "- For {product}: the documents name different manufacturers ({values}). Please tell "
        "us which company makes the product and where."
    ),
    "req.R005": (
        "- Please send a cross-reference table confirming that our {product} corresponds to "
        "your part number {part}."
    ),
    "req.R006": "- For {product}: please send an up-to-date version of {file}.",
    "req.R006.covering": (
        "- For {product}: {file} is valid from {start} to {end}. Please send a declaration "
        "that covers the invoice(s) of {dates}."
    ),
    "req.R007": (
        "- For {product}: please send a complete bill of materials with the country of origin "
        "of each component ({file} leaves some details blank)."
    ),
    "req.R008": (
        "- For {product}: the goods ship from {ship} and the declared origin is {origin}. "
        "Please tell us where the product is manufactured (site and country)."
    ),
    "req.R009": "- Please send a clearer copy of {file}; part of it could not be read reliably.",
    "req.R010": (
        "- For {product}: please confirm the country of origin and send a document that "
        "supports it."
    ),
    "req.R011": (
        "- For {product}: a document names a manufacturing site in {sites}, while the "
        "declared origin is {origin}. Please explain where the last substantial processing "
        "takes place and send a document that supports it."
    ),
    "req.other": "- For {product}: please send more information (our reference: {rule}).",
    # -------------------------------------------------- API error messages
    "err.requirement_not_found": "Checklist item not found",
    "err.requirement_exists": "This document is already on the list.",
    "err.bad_doc_type": "Unknown document type.",
    "err.nothing_to_request": "There is nothing to ask this supplier for.",
    "err.case_not_found": "Case not found",
    "err.flag_not_found": "Flag not found",
    "err.document_not_found": "Document not found",
    "err.extraction_not_found": "Extracted field not found",
    "err.import_not_found": "Import not found",
    "err.match_not_found": "Match candidate not found",
    "err.product_not_found": "Product not found",
    "err.supplier_not_found": "Supplier not found",
    "err.workspace_not_found": "Workspace not found",
    "err.db_not_configured": "Database is not configured",
    "err.file_missing": "The stored file is missing",
    "err.sign_in": "Sign in to use this app.",
    "err.access_code": "The access code is not right.",
    "err.supplier_not_in_workspace": "Supplier not found in this workspace.",
    "err.product_not_in_workspace": "Product not found in this workspace.",
    "err.document_not_in_workspace": "Document not found in this workspace.",
    "err.already_in_case": "This document belongs to another case. Detach it there first.",
    "err.not_in_case": "This document is not attached to this case.",
    "err.period_incomplete": "A period needs both a start and an end date.",
    "err.period_order": "The period cannot end before it starts.",
    "err.case_has_decisions": (
        "This case has review decisions, so it cannot be deleted. Archive it instead."
    ),
    "err.case_title_mismatch": "Type the case title exactly to delete it.",
    "err.not_demo": "Only a demo workspace can be reset.",
    "err.needs_correction": "This value was not understood. Correct it instead of confirming.",
    "err.value_required": "A correction needs a value.",
    "err.enter_value": "Enter a value.",
    "err.value_too_long": "Keep the value under {n} characters.",
    "err.country_value": "Enter a country name or a two-letter ISO code (e.g. CN).",
    "err.date_value": "Enter a clear date, for example 2026-08-03.",
    "err.eu_not_preferential": "EU is only valid for preferential origin. Enter one country.",
    "err.origin_kind_value": "Enter preferential or non-preferential.",
    "err.bad_decision": "Use accept, dismiss or needs_info.",
    "err.note_required": "Say why the flag is dismissed (a note is required).",
    "err.already_committed": "This import was already committed.",
    "err.invalid_mapping": "The column mapping is not valid.",
    "err.not_validated": "Submit a column mapping before committing.",
    "err.conflict": "Data changed since validation. Submit the mapping again.",
    "err.file_empty": "The file is empty.",
    "err.file_too_large": "The file is larger than {n} MB.",
    "err.not_pdf": "The file is not a PDF.",
    "err.too_many_pages": "The PDF has more than {n} pages.",
    "err.no_pages": "The PDF has no pages.",
    "err.page_chars": "A page has more than {n} characters.",
    "err.password_pdf": "Password-protected PDFs are not supported.",
    "err.pdf_unreadable": "The PDF could not be read.",
    "err.busy": "The server is busy reading other files. Please try again shortly.",
    "err.timeout": "Reading the PDF took longer than {n} seconds.",
    "err.memory": "The PDF needs too much memory to read.",
    "err.unpacked": "The PDF is too large when unpacked.",
    "err.filter": "PDFs using the {name} filter are not supported.",
    "err.too_much_text": "The PDF has too much text.",
    "err.reuses": "The PDF reuses embedded objects too many times.",
    "err.invalid_request": "Invalid request",
    "err.internal": "Something went wrong on the server.",
    "err.rate_limited": "Too many requests. Please wait a moment and try again.",
    "err.no_original_file": "This import has no stored file. Upload the file again.",
    "err.too_big_to_correct": "The file is too large for a corrected copy (over {n} cells).",
    "err.not_checked_yet": "Check the column mapping first.",
    "err.unreadable_copy": "The stored file could not be opened again.",
    # -------------------------------------------------- spreadsheet import issues (D-044)
    "imp.missing.country": "Country is required.",
    "imp.missing.supplier_code": "Supplier code is required.",
    "imp.missing.legal_name": "Legal name is required.",
    "imp.missing.hq_country": "HQ country is empty.",
    "imp.missing.sku": "SKU is required.",
    "imp.missing.name": "Product name is required.",
    "imp.invalid_country": "'{raw}' is not a known country.",
    "imp.country_converted": "'{raw}' read as {code}.",
    "imp.unknown_role": "Role '{raw}' not recognised.",
    "imp.duns_format": "DUNS should have 9 digits.",
    "imp.invalid_hs": "HS code must be 6-10 digits.",
    "imp.gtin_check_digit": "GTIN check digit is wrong.",
    "imp.invalid_relation": "Use manufactures, sells or distributes.",
    "imp.duplicate": "Same as row {row}.",
    "imp.unknown_supplier": (
        "No supplier with this code; product is imported without a supplier link."
    ),
    # -------------------------------------------------- corrected copy of the file (D-044)
    "fix.written": "OriginIQ: your file said “{before}”; saved as “{after}” ({why}).",
    "fix.why.country": "country code",
    "fix.why.code": "codes in capitals",
    "fix.error": "OriginIQ, row not saved: {message}",
    "fix.warning": "OriginIQ, please check: {message}",
    "fix.formula": (
        "OriginIQ: this cell holds a formula, so it was not changed. Value OriginIQ saved: "
        "“{after}”."
    ),
    "fix.sheet.title": "OriginIQ",
    "fix.sheet.intro": (
        "Changes and problems OriginIQ found in “{file}” on {date}. Yellow: written in the "
        "standard form. Red: error, the row was not saved. Orange: please check. Your "
        "original file was not changed."
    ),
    "fix.sheet.none": "No changes or problems found.",
    "fix.col.sheet": "Sheet",
    "fix.col.row": "Row",
    "fix.col.column": "Column",
    "fix.col.kind": "What",
    "fix.col.before": "In your file",
    "fix.col.after": "Saved as",
    "fix.col.note": "Note",
    "fix.kind.written": "Written in standard form",
    "fix.kind.error": "Error: row not saved",
    "fix.kind.warning": "Please check",
    "fix.kind.formula": "Formula: not changed",
    "fix.file_suffix": "corrected",
}

ES: dict[str, str] = {
    "place.page": "página {n}",
    "place.row": "fila {n}",
    "place.label": "{file} · {where}",
    "sev.high": "alta",
    "sev.medium": "media",
    "sev.low": "baja",
    "sev.info": "info",
    "nar.rules_ran": "Se aplicaron las reglas {rules} a estas pruebas; {open}",
    "nar.open_one": "hay 1 alerta abierta.",
    "nar.open_many": "hay {n} alertas abiertas.",
    "nar.not_analyzed": "El caso aún no se ha analizado, así que no se ha aplicado ninguna regla.",
    "nar.claim": "{who} ({source}, {label}) indica que el {claim} es {shown}.",
    "nar.source.document": "documento",
    "nar.source.master": "datos maestros",
    "nar.printed_as": "{value} (impreso como «{printed}»)",
    "nar.claim.declared_origin": "origen declarado",
    "nar.claim.preferential_origin": "origen preferencial",
    "nar.claim.preferential_origin_under": "origen preferencial ({agreement})",
    "nar.claim.manufacturing_country": "país del lugar de fabricación",
    "nar.claim.manufacturer": "fabricante",
    "nar.claim.ship_from_country": "país de envío",
    "nar.claim.hq_country": "país de la sede",
    "nar.claim.operating_country": "país de actividad",
    "nar.review.unreviewed": "sin revisar",
    "nar.review.accepted": "aceptada por un revisor",
    "nar.review.dismissed": "descartada por un revisor",
    "nar.review.needs_info": "el revisor pidió más información",
    "nar.flag_headline": "Alerta {rule} ({severity}, {review}): {title}.",
    "nar.flag_text": "{headline} {explanation}",
    "nar.one_source": "Una fuente indica el {claim}: {value}.",
    "nar.two_sources": "Las dos fuentes indican el mismo {claim}: {value}.",
    "nar.all_sources": "Las {n} fuentes indican el mismo {claim}: {value}.",
    "nar.count_one": "{value} (1 fuente)",
    "nar.count_many": "{value} ({n} fuentes)",
    "nar.disagree": "Las fuentes no coinciden en el {claim}: {parts}.",
    "nar.more_flags": "Hay {n} alertas abiertas más en el panel.",
    "nar.no_source": "Ninguna fuente indica el {claim}.",
    "nar.caveat": (
        "Este resumen solo recoge lo que dicen las fuentes; no es una determinación legal "
        "del origen. Solo la decisión de un revisor puede establecer el origen."
    ),
    # -------------------------------------------------- evidence notes
    "ev.no_origin_statement": "no se encontró ninguna declaración de origen",
    "ev.no_documents": "no hay documentos en el caso",
    "ev.printed": " (impreso «{shown}»)",
    "ev.claim.declares_origin": "{who} declara origen {value}{printed}",
    "ev.claim.records_origin": "{who} registra origen {value}{printed}",
    "ev.claim.records_hq": "{who} registra la sede del proveedor en {value}{printed}",
    "ev.claim.names_manufacturer": "{who} indica como fabricante a {value}{printed}",
    "ev.claim.names_site": "{who} indica una planta de fabricación en {value}{printed}",
    "ev.claim.ships_from": "{who} envía desde {value}{printed}",
    "ev.claim.declares_pref_origin": (
        "{who} declara origen preferencial {value}{agreement}{printed}"
    ),
    "ev.under": " ({agreement})",
    "ev.part_number": "referencia «{part}»",
    "ev.product_record": "ficha del producto {sku}",
    "ev.valid_until": "válido hasta {valid_to}",
    "ev.valid_from": "válido desde {valid_from}",
    "ev.invoice_dated": "factura con fecha {issued}",
    "ev.dated": "con fecha {issued}",
    "ev.no_bom_lines": "no se encontraron líneas en la lista de materiales",
    "ev.bom_line_missing": "línea {line}: {missing}",
    "ev.read_as": "leído como {value}",
    "ev.not_understood": "no entendido",
    "bom.no.component": "sin componente",
    "bom.no.part": "sin referencia",
    "bom.no.quantity": "sin cantidad",
    "bom.no.origin": "sin origen",
    "field.declared_origin": "origen declarado",
    "field.ship_from_country": "país de envío",
    "field.manufacturing_country": "país de fabricación",
    "field.manufacturer_name": "nombre del fabricante",
    "field.part_number": "referencia",
    "field.document_date": "fecha del documento",
    "field.valid_to": "válido hasta",
    "field.valid_from": "válido desde",
    "field.bom_line": "línea de la lista de materiales",
    "field.origin_kind": "tipo de origen",
    "field.preference_agreement": "acuerdo preferencial",
    # -------------------------------------------------- extraction notes (doc_extract)
    "ext.after_label": "Encontrado tras la etiqueta «{label}:».",
    "ext.no_name": "Tras «{label}:» no hay ningún nombre utilizable.",
    "ext.name": "Encontrado tras la etiqueta «{label}:». Normalizado para buscar coincidencias.",
    "ext.identifier": (
        "Encontrado tras la etiqueta «{label}:». Se quitaron espacios, puntos y guiones "
        "para buscar coincidencias."
    ),
    "ext.country_unknown": "«{raw}» tras «{label}:» no es un país que conozcamos.",
    "ext.country": "Encontrado tras la etiqueta «{label}:» y convertido a código ISO.",
    "ext.place_unknown": "No hay ningún país conocido al final de «{raw}» tras «{label}:».",
    "ext.place_last": "País tomado de la última parte del lugar tras «{label}:».",
    "ext.date_unknown": "«{raw}» tras «{label}:» no es una fecha que podamos leer.",
    "ext.date_ambiguous": (
        "«{raw}» puede ser día/mes o mes/día. Leído como día/mes ({iso}); revíselo."
    ),
    "ext.date": "Encontrado tras la etiqueta «{label}:» y convertido a fecha ISO.",
    "ext.bom_origin_unknown": (
        "Línea de la lista de materiales leída, pero el origen «{origin}» no es un país que "
        "conozcamos."
    ),
    "ext.bom": "Línea de la lista de materiales leída por la disposición de sus columnas.{missing}",
    "ext.bom_missing": " Sin rellenar: {fields}.",
    "ext.eu_preferential": (
        "Encontrado tras «{label}:». «UE» solo se usa como origen preferencial, y esta línea "
        "lo dice."
    ),
    "ext.eu_document_preferential": (
        "Encontrado tras «{label}:». «UE» se acepta porque el documento indica origen "
        "preferencial (tipo de origen)."
    ),
    "ext.eu_not_preferential": (
        "«UE» tras «{label}:» no es un país. Solo vale como origen preferencial, y el documento "
        "no dice que lo sea. Corrígelo con un país, o revisa el tipo de origen."
    ),
    "ext.origin_kind": "Encontrado tras la etiqueta «{label}:».",
    "ext.origin_kind_unknown": (
        "«{raw}» tras «{label}:» no es un tipo de origen que conozcamos (preferencial / no "
        "preferencial)."
    ),
    "bom.field.component": "componente",
    "bom.field.part": "referencia",
    "bom.field.quantity": "cantidad",
    "bom.field.origin": "origen",
    # -------------------------------------------------- R001
    "r001.title": "Ningún documento declara un origen",
    "r001.explanation": (
        "Ninguno de los {count} documento(s) de este caso indica un país de origen para el "
        "producto."
    ),
    # -------------------------------------------------- R002
    "r002.title": "Los documentos declaran orígenes distintos: {values}",
    "r002.explanation": (
        "{statements} declaraciones de origen en los documentos nombran {count} países "
        "distintos ({values}). Como mucho una puede ser correcta para el mismo producto."
    ),
    "r002.explanation_preferential": (
        "{statements} declaraciones de origen preferencial bajo {agreement} nombran {count} "
        "orígenes distintos ({values}). Como mucho una puede ser correcta para el mismo producto "
        "con ese acuerdo."
    ),
    "r002.no_agreement": "un acuerdo que no se nombra",
    # -------------------------------------------------- R003
    "r003.title": "El origen registrado {origin} puede ser solo el país de la sede del proveedor",
    "r003.explanation": (
        "La ficha del producto indica origen {origin}, que también es el país de la sede del "
        "proveedor, y ninguna prueba muestra fabricación en {origin}.{others} Una sede no es "
        "donde se fabrican los productos."
    ),
    "r003.others": " Los documentos declaran {values} en su lugar.",
    # -------------------------------------------------- R004
    "r004.title": "Los documentos no coinciden en quién es el fabricante",
    "r004.reason.many": "Los documentos nombran {count} fabricantes distintos.",
    "r004.reason.supplier": (
        "El proveedor del caso figura como fabricante, pero un documento nombra otra empresa."
    ),
    "r004.explanation": (
        "{reason} Uno de ellos puede ser un comerciante o intermediario, no la empresa que "
        "fabrica los productos."
    ),
    # -------------------------------------------------- R005
    "r005.title": "La referencia {part} no es de {sku}",
    "r005.explanation": (
        "{file} menciona la referencia «{part}», que no coincide con ningún identificador del "
        "producto {sku}; {match}. El documento puede tratar de otra variante."
    ),
    "r005.match.confirmed": "aun así, una persona confirmó que se refiere a este producto",
    "r005.match.pending": "una posible coincidencia espera una decisión",
    "r005.match.rejected": "la posible coincidencia fue rechazada",
    "r005.match.none": "no se encontró ninguna posible coincidencia",
    # -------------------------------------------------- R006
    "r006.not_covering.title": "{file} no cubre la factura del {dates}",
    "r006.not_covering.explanation": (
        "El documento es válido del {start} al {end}. La factura con fecha {dates} "
        "({invoices}) queda fuera de ese periodo, y ningún otro documento de origen del caso "
        "la cubre. La fecha de la factura se usa en lugar de la fecha de importación; "
        "compruebe qué declaración cubría el envío."
    ),
    "r006.expired.title": "{file} caducó el {valid_to}",
    "r006.expired.explanation": (
        "El documento es válido hasta el {valid_to}, antes de la fecha de verificación del "
        "caso ({check_date})."
    ),
    "r006.stale.title": "{file} tiene {age} meses",
    "r006.stale.explanation": (
        "El documento tiene fecha {issued}, {age} meses antes de la fecha de verificación, y "
        "no indica fecha de fin; los documentos de este tipo con más de {max_age} meses se "
        "consideran desactualizados."
    ),
    # -------------------------------------------------- R007
    "r007.empty.title": "{file} no tiene líneas legibles",
    "r007.empty.explanation": "La lista de materiales no contiene líneas de componentes.",
    "r007.title": "{file}: {incomplete} de {lines} líneas incompletas",
    "r007.explanation": (
        "{incomplete} línea(s) de la lista de materiales dejan algo en blanco; {no_origin} "
        "sin origen del componente. Sin el origen de los componentes no se puede comprobar "
        "el origen del producto terminado."
    ),
    # -------------------------------------------------- R008
    "r008.title": "Se envía desde {ship}, pero el origen declarado es {origin}",
    "r008.explanation": (
        "Los productos se envían desde {ship}, mientras que los documentos declaran origen "
        "{origin}, y ningún documento nombra un lugar de fabricación. Es normal en productos "
        "en tránsito o vendidos por un comerciante, pero no consta dónde se fabrican."
    ),
    # -------------------------------------------------- R009
    "r009.title": "Revisar «{raw}» ({field})",
    "r009.explanation": (
        "El valor «{raw}» de {file} se leyó con una confianza de {confidence} (por debajo de "
        "{threshold}) y nadie lo ha revisado todavía. Las reglas que lo usan pueden fallar "
        "hasta que se revise."
    ),
    # -------------------------------------------------- R010
    "r010.title": "Sus datos dicen origen {origin}; los documentos dicen {values}",
    "r010.explanation": (
        "La ficha del producto indica origen {origin}, pero ninguna de las {statements} "
        "declaraciones de origen de los documentos dice {origin} (dicen {values}). O sus "
        "datos están desactualizados o mal, o lo están los documentos: una persona tiene "
        "que averiguar cuál."
    ),
    # -------------------------------------------------- R011
    "r011.title": "Fabricado en {sites}, pero el origen declarado es {origin}",
    "r011.explanation": (
        "Un documento indica una planta de fabricación en {sites}, mientras que los documentos "
        "declaran origen {origin}, y no se conoce ninguna planta en {origin}. Puede ser "
        "correcto: el origen suele estar donde ocurre la última transformación sustancial, que "
        "puede no ser la planta indicada, o la planta puede fabricar solo una parte. Pero hay "
        "que explicarlo. OriginIQ no decide cuál es el correcto."
    ),
    # -------------------------------------------------- printable report
    "rep.oneline": (
        "No es una determinación legal del origen: este informe muestra lo que dicen las "
        "fuentes y lo que encontraron las reglas. Solo la decisión de un revisor "
        "establece el origen."
    ),
    "rep.sec.snapshot": "Resumen ejecutivo",
    "rep.sec.actions": "Acciones",
    "rep.sec.matrix": "Lo que dicen las fuentes (no es una decisión)",
    "rep.sec.rule_results": "Reglas y sus resultados",
    "rep.sec.appendix": "Anexo técnico",
    "rep.appendix.note": (
        "Cómo se obtuvieron los resultados: el texto del resumen, los datos del caso, "
        "cada afirmación con su fuente, los archivos y el registro de auditoría completo."
    ),
    "rep.src.your_records": "sus datos maestros ({label})",
    "rep.act.asked": "se preguntó al proveedor el {date}",
    "rep.act.not_asked": "aún no se ha preguntado",
    "rep.who.the_supplier": "El proveedor",
    "rep.who.supplier": "Proveedor: {name}",
    "rep.who.master": "Su equipo de datos maestros (interno)",
    "rep.who.you": "Usted: compruebe la lectura en el documento",
    "rep.state.add_documents": "Abierto: el caso aún no tiene documentos",
    "rep.state.review_fields": (
        "Abierto: faltan por revisar lecturas de los documentos y coincidencias de nombres"
    ),
    "rep.state.analyse": "Abierto: hay que analizarlo (algo cambió desde el último análisis)",
    "rep.state.review_flags": "Abierto: {n} alerta(s) sin revisar",
    "rep.state.waiting_for_info": "Abierto: esperando la respuesta de {who} ({rules}), {asked}",
    "rep.state.report": "Todas las alertas tienen decisión; aún no hay conclusión del analista",
    "rep.state.concluded": "Listo para archivar: conclusión registrada por {who} el {date}",
    "rep.state.archived": "(archivado)",
    "rep.risk.not_analyzed": "Desconocido: el caso no se ha analizado",
    "rep.risk.none": "No hay alertas abiertas",
    "rep.risk.level": "{sev}, según la alerta abierta más grave: {rule} {title}",
    "rep.snap.status": "Estado",
    "rep.snap.risk": "Nivel de riesgo",
    "rep.snap.how": (
        "Nivel de riesgo = la gravedad de la alerta abierta más seria (una regla fija, "
        "sin puntuación). Las líneas de arriba son plantillas fijas rellenadas con los "
        "datos del caso y citan sus fuentes."
    ),
    "rep.snap.value_sources": "{value} según {sources}",
    "rep.snap.origin_none": "Ninguna fuente indica un origen declarado.",
    "rep.snap.origin_conflict": "Las fuentes no coinciden en el origen declarado: {parts}.",
    "rep.snap.origin_one": "Solo una fuente indica un origen declarado: {value} según {sources}.",
    "rep.snap.origin_agree": "Las {n} fuentes que indican un origen declarado coinciden: {parts}.",
    "rep.snap.other_conflicts": "Las fuentes tampoco coinciden en: {names}.",
    "rep.snap.no_other_conflicts": "Ninguna otra pregunta está en conflicto entre las fuentes.",
    "rep.snap.flags": "{n} alerta(s) abierta(s), {u} sin revisar: vea Acciones.",
    "rep.snap.no_flags": "No hay alertas abiertas con las pruebas actuales.",
    "rep.snap.concl": "Conclusión del analista ({who}, {date}): {country}, {kind}.",
    "rep.snap.no_concl": "No hay conclusión del analista: el origen no está establecido.",
    "rep.act.r005": (
        "Falta un documento de equivalencias: {doc} muestra el número de pieza {part}, "
        "que no es ninguno de sus identificadores para este producto ({ours})"
    ),
    "rep.act.r005_action": (
        "Pida una tabla de equivalencias que relacione su número de pieza con el de ustedes."
    ),
    "rep.act.normalised": "Comparado tras normalizar: {ids}",
    "rep.act.missing": "No hay {type} en el caso",
    "rep.act.impact_bom": "Recomendable, según el uso: necesaria para el origen preferencial",
    "rep.act.impact_rec": "Recomendable, según el uso",
    "rep.act.impact_needed": "Necesario para comparar las fuentes",
    "rep.act.request_rec": "Solicítelo si el uso de este producto lo requiere.",
    "rep.act.request": "Solicítelo.",
    "rep.act.missing_state": "Falta",
    "rep.th.gap": "Carencia",
    "rep.th.impact": "Impacto",
    "rep.th.action": "Acción",
    "rep.th.ask": "A quién preguntar",
    "rep.th.state": "Estado",
    "rep.th.question": "Pregunta",
    "rep.th.stated": "Valor indicado y fuente",
    "rep.th.result": "Resultado",
    "rep.actions.none": "Nada que preguntar: no hay alertas abiertas ni faltan pruebas.",
    "rep.actions.other": "Otros puntos abiertos",
    "rep.matrix.note": (
        "Cada línea es lo que indica una fuente, no una decisión. Solo la conclusión del "
        "analista puede establecer el origen."
    ),
    "rep.matrix.agree": "coinciden",
    "rep.matrix.conflict": "conflicto",
    "rep.matrix.one": "una fuente",
    "rep.matrix.none": "sin fuente",
    "rep.rr.not_run": "No ejecutada (aún no hay análisis)",
    "rep.rr.not_fired": "No saltó",
    "rep.rr.open": "Abierta ({n}): {states}",
    "rep.rr.resolved": "Resuelta ({n}): {why}",
    "rep.flag.current": "Decisión actual",
    "rep.flag.earlier": (
        "{n} decisión(es) anterior(es) (todas se conservan en el registro de auditoría)"
    ),
    "rep.demo": "Datos de demo: todas las empresas, productos y documentos son ficticios.",
    "rep.caveat": (
        "Advertencia para el revisor: este informe ordena lo que dicen las fuentes y lo "
        "que encontraron las reglas. No es una determinación legal del país de origen, "
        "ni una clasificación arancelaria, ni asesoramiento legal. Solo la decisión de "
        "un revisor puede establecer el origen."
    ),
    "rep.print_hint": "Para crear un PDF, use Imprimir → Guardar como PDF en su navegador.",
    "rep.not_analyzed": "El caso aún no se ha analizado: no hay declaraciones ni alertas.",
    "rep.no_subject": "sin indicar",
    "rep.never": "nunca",
    "rep.none": "ninguno",
    "rep.title": "{app} revisión de pruebas de origen · {case}",
    "rep.header": "{app} · Revisión de pruebas de origen",
    "rep.sec.summary": "Texto del resumen",
    "rep.sec.conclusion": "Conclusión del analista",
    "rep.sec.facts": "Datos del caso",
    "rep.sec.dashboard": "Panel del caso",
    "rep.sec.flags": "Alertas",
    "rep.sec.claims": "Declaraciones de origen en detalle",
    "rep.sec.gaps": "Huecos y preguntas abiertas",
    "rep.sec.sources": "Fuentes",
    "rep.sec.rules": "Reglas aplicadas",
    "rep.sec.history": "Registro de auditoría",
    "rep.gaps.none": "No hay huecos registrados.",
    "rep.fact.supplier": "Proveedor",
    "rep.fact.product": "Producto",
    "rep.fact.status": "Estado del caso",
    "rep.fact.check_date": "Fecha de verificación",
    "rep.fact.analyzed": "Último análisis",
    "rep.fact.documents": "Documentos",
    "rep.fact.claims": "Declaraciones",
    "rep.fact.open_flags": "Alertas abiertas",
    "rep.fact.generated": "Informe generado",
    "rep.src.llm": "Escrito por IA ({provider}, {model}) y comprobado con las pruebas",
    "rep.src.template": "Escrito sin IA (plantilla fija)",
    "rep.src.when": "{source} el {when} UTC por {who}.",
    "rep.src.fresh": "Escrito sin IA (plantilla fija) para este informe.",
    "rep.src.stale": "El resumen guardado es anterior al último análisis, así que no se usó.",
    "rep.h.cited": "Pruebas citadas",
    "rep.th.id": "Id",
    "rep.th.says": "Qué dice",
    "rep.th.source": "Fuente",
    "rep.th.view": "Vista",
    "rep.th.status": "Estado",
    "rep.th.based_on": "Basado en",
    "rep.th.value": "Valor",
    "rep.th.stated_by": "Lo indica",
    "rep.th.source_evidence": "Fuente y pruebas",
    "rep.th.file": "Archivo",
    "rep.th.type": "Tipo",
    "rep.th.pages": "Páginas",
    "rep.th.fields": "Campos leídos",
    "rep.th.sha": "SHA-256",
    "rep.th.rule": "Regla",
    "rep.th.version": "Versión",
    "rep.th.name": "Nombre",
    "rep.th.fires": "Se activa cuando",
    "rep.th.when": "Cuándo (UTC)",
    "rep.th.what": "Qué",
    "rep.th.who": "Quién",
    "rep.th.details": "Detalles",
    "rep.gap.missing_types": "Tipos de prueba que faltan en el caso: {names}.",
    "rep.claims.set_aside_title": "Líneas de otros productos (no se usan)",
    "rep.claims.set_aside_note": (
        "Estos documentos listan varios números de pieza. Arriba solo se usan las líneas "
        "bajo el producto de este caso; estas líneas son de otros números de pieza."
    ),
    "rep.claims.set_aside_line": "{label} «{raw}» bajo el número de pieza {part} en {doc}",
    "rep.gap.unreadable": (
        "{label} «{raw}» en {doc} no se pudo leer; un revisor debe corregirlo antes de "
        "que cuente como prueba."
    ),
    "rep.gap.pending_matches": (
        "{n} coincidencia(s) de proveedor/producto esperan la decisión de un revisor."
    ),
    "rep.gap.unmatched": "«{raw}» en {doc} no coincide con ningún registro de sus datos.",
    "rep.gap.needs_info": "Un revisor pidió más información sobre la alerta {rule}: {title}.",
    "rep.gap.unreviewed": "{n} alerta(s) abierta(s) aún sin revisar.",
    "rep.dimline.completeness": "Hay: {have}. Falta: {miss}.",
    "rep.dimline.no_conflicts": "No hay alertas de conflicto abiertas.",
    "rep.dimline.conflicts": "{n} alerta(s) de conflicto abierta(s): {rules}.",
    "rep.dimline.identity": "Nivel: {level}; confirmadas {confirmed}, pendientes {pending}.",
    "rep.dimline.freshness": "Verificado el {date}. {parts}.",
    "rep.dimline.no_origin_docs": "no hay documentos de origen",
    "rep.dimline.origin": (
        "Declarado en documentos: {declared}. Registrado en sus datos: {recorded}."
    ),
    "rep.flag.review": "{rule_name} · Revisión: {review}",
    "rep.flag.action": "Acción sugerida:",
    "rep.flag.inputs": "Valores que usó la regla: {inputs}",
    "rep.flag.unconfirmed": (
        "Depende de una lectura que nadie ha confirmado todavía: {items}. Confírmela o "
        "corríjala en el documento antes de fiarse de esta alerta."
    ),
    "rep.flag.unconfirmed_item": (
        "«{raw}» ({field}, leído como {read_as}, confianza {confidence}, {label})"
    ),
    "rep.flag.evidence": "Pruebas",
    "rep.flag.decisions": "Decisiones",
    "rep.flag.decision_by": "{decision} por {who}, {when} UTC",
    "rep.flags.none": "Ninguna regla encontró un problema en las pruebas actuales.",
    "rep.flags.resolved": "Resueltas",
    "rep.claim.printed": "(impreso «{value}»)",
    "rep.claim.mine": "(sus registros)",
    "rep.claims.none": "No se encontraron declaraciones.",
    "rep.claims.disagree": "las fuentes no coinciden",
    "rep.claims.no_source": "Ninguna fuente lo indica.",
    "rep.src.documents": "Documentos",
    "rep.src.fields": "{n} ({pending} pendientes de revisión)",
    "rep.src.master": "Sus datos maestros",
    "rep.src.no_master": "No se usaron declaraciones de datos maestros.",
    "rep.claim.hq_country": "Sede",
    "rep.claim.operating_country": "Centro de actividad",
    "rep.claim.ship_from_country": "País de expedición (envío)",
    "rep.claim.manufacturing_country": "Lugar de fabricación",
    "rep.claim.declared_origin": "Origen declarado",
    "rep.claim.manufacturer": "Fabricante",
    "rep.dim.evidence_completeness": "Pruebas completas",
    "rep.dim.data_consistency": "Consistencia de datos",
    "rep.dim.supplier_identity": "Identidad del proveedor",
    "rep.dim.document_freshness": "Vigencia de documentos",
    "rep.dim.origin_conflict": "Declaraciones de origen",
    "rep.dimstatus.good": "Bien",
    "rep.dimstatus.warn": "Revisar",
    "rep.dimstatus.bad": "Problema",
    "rep.dimstatus.unknown": "Sin datos",
    "rep.review.unreviewed": "Sin revisar",
    "rep.review.accepted": "Aceptada",
    "rep.review.dismissed": "Descartada",
    "rep.review.needs_info": "Falta información",
    "rep.decision.accept": "Aceptada",
    "rep.decision.dismiss": "Descartada",
    "rep.decision.needs_info": "Falta información",
    "rep.decision.reopened": "Reabierta (los valores cambiaron desde esta decisión)",
    "rep.decision.values_then": "valores entonces: {inputs}",
    "rep.resolved.data_changed": "cambiaron los datos (se corrigió o actualizó un valor)",
    "rep.resolved.document_removed": "se quitó del caso un documento de sus pruebas",
    "rep.resolved.rule_disabled": "se desactivó la regla (el problema puede seguir ahí)",
    "rep.resolved.rule_changed": "cambió la lógica de la regla (nueva versión)",
    "rep.resolved.unknown": "motivo no registrado (resuelta antes de guardar motivos)",
    "rep.evtype.origin_document": "declaración o certificado",
    "rep.evtype.invoice": "factura",
    "rep.evtype.tech_sheet": "ficha técnica",
    "rep.evtype.bom": "lista de materiales",
    "rep.evtype.manufacturer": "fabricante indicado",
    "rep.field.declared_origin": "Origen declarado",
    "rep.field.manufacturing_country": "Lugar de fabricación",
    "rep.field.ship_from_country": "País de envío",
    "rep.field.supplier_name": "Nombre del proveedor",
    "rep.field.manufacturer_name": "Fabricante",
    "rep.field.part_number": "Referencia",
    "rep.field.document_date": "Fecha del documento",
    "rep.field.valid_to": "Válido hasta",
    "rep.event.case.created": "Caso creado",
    "rep.event.document.attached": "Documento añadido",
    "rep.event.document.detached": "Documento quitado",
    "rep.event.case.analyzed": "Caso analizado",
    "rep.event.match.confirm": "Coincidencia confirmada",
    "rep.event.match.reject": "Coincidencia rechazada",
    "rep.event.flag.accept": "Alerta aceptada",
    "rep.event.flag.dismiss": "Alerta descartada",
    "rep.event.flag.needs_info": "Alerta: falta información",
    "rep.event.flag.info_requested": "Se preguntó al proveedor por una alerta",
    "rep.event.narrative.generated": "Resumen escrito",
    "rep.event.flag.reopened": "Alerta reabierta (cambiaron los valores)",
    "rep.event.case.conclusion": "Conclusión del analista registrada",
    "rep.gap.no_conclusion": "Aún no hay conclusión del analista.",
    "rep.gap.conclusion_expired": "La conclusión del analista caducó el {date}: revísala de nuevo.",
    "rep.gap.conclusion_evidence_gone": (
        "Algunas pruebas de la conclusión del analista ya no están en el caso: revísala de nuevo."
    ),
    "rep.concl.none": "Aún no hay conclusión. Solo una persona puede registrarla.",
    "rep.concl.by_person": (
        "Registrada por {who} el {when} UTC. Es la conclusión del "
        "analista; {app} no la ha determinado."
    ),
    "rep.concl.country": "País de origen",
    "rep.concl.kind": "Tipo de origen",
    "rep.concl.framework": "Acuerdo",
    "rep.concl.jurisdiction": "Jurisdicción",
    "rep.concl.valid_until": "Válida hasta",
    "rep.concl.no_end": "sin fecha de fin",
    "rep.concl.expired": "caducada",
    "rep.concl.note": "Nota",
    "rep.concl.evidence": "Basada en estas pruebas",
    "rep.concl.gone": "ya no está en el caso tras un análisis posterior",
    "rep.concl.open_high": "Alertas altas abiertas al registrarla: {flags}",
    "rep.concl.earlier": "Conclusiones anteriores",
    "rep.concl.earlier_line": "{country} ({kind}) por {who}, {when} UTC",
    "rep.kind.non_preferential": "No preferencial",
    "rep.kind.preferential": "Preferencial",
    "rep.kind.not_stated": "tipo no indicado",
    "rep.claims.kinds_note": (
        "El origen preferencial (con un acuerdo comercial) y el no preferencial (dónde se fabrica) "
        "son preguntas distintas. Solo se comparan declaraciones del mismo tipo; una declaración "
        "que no indica su tipo se compara con las no preferenciales."
    ),
    "rep.rel.supports": "apoya",
    "rep.rel.contradicts": "contradice",
    "rep.rel.context": "contexto",
    "rep.fresh.current": "vigente",
    "rep.fresh.not_covering": "no cubre la fecha de una factura",
    "rep.fresh.stale": "desactualizado",
    "rep.fresh.expired": "caducado",
    "rep.fresh.undated": "sin fecha",
    "rep.level.person": "confirmado por una persona",
    "rep.level.exact": "coincidencia exacta",
    "rep.level.candidate": "posible coincidencia",
    "rep.level.unresolved": "sin resolver",
    "rep.level.no_supplier": "sin proveedor",
    "rep.status.open": "abierto",
    "rep.status.in_review": "en revisión",
    "rep.status.needs_info": "falta información",
    "rep.status.closed": "cerrado",
    "rep.doctype.invoice": "factura",
    "rep.doctype.origin_declaration": "declaración de origen",
    "rep.doctype.origin_certificate": "certificado de origen",
    "rep.doctype.tech_sheet": "ficha técnica",
    "rep.doctype.bom": "lista de materiales",
    "rep.doctype.packing_list": "lista de embalaje",
    "rep.doctype.other": "otro",
    # -------------------------------------------------- document types (checklist, D-043)
    "doc.invoice": "Factura comercial",
    "doc.origin_declaration": "Declaración de origen del proveedor",
    "doc.origin_certificate": "Certificado de origen",
    "doc.tech_sheet": "Ficha técnica",
    "doc.bom": "Lista de materiales",
    "doc.packing_list": "Lista de empaque",
    "doc.other": "Otro documento",
    # -------------------------------------------------- chase email draft (Stage 9.2)
    "chase.subject": "Documentos pendientes de {supplier}",
    "chase.greeting": "Estimado equipo de {supplier}:",
    "chase.intro": (
        "Estamos actualizando nuestros registros de proveedores. Les agradeceríamos "
        "que nos enviaran lo siguiente:"
    ),
    "chase.line": "- {doc} para {product}: {reason}.",
    "chase.line_all": "- {doc} que cubra todos los productos que nos suministran: {reason}.",
    "chase.reason.missing": "no consta en nuestros archivos",
    "chase.reason.expired": "la versión que tenemos venció el {date}",
    "chase.reason.due_soon": "la versión que tenemos vence el {date}",
    "chase.dates": (
        "Por favor, asegúrense de que cada documento indique la fecha de emisión y la "
        "fecha hasta la que es válido."
    ),
    "chase.thanks": "Muchas gracias,",
    "chase.signature": "[Su nombre]",
    "chase.subject_info": "Información pendiente de {supplier}",
    "chase.intro_info": (
        "Estamos comprobando el origen de los productos que nos suministran. Les "
        "agradeceríamos su ayuda con lo siguiente:"
    ),
    "chase.info_intro": "También necesitamos más información sobre lo siguiente:",
    "req.no_product": "nuestro producto",
    "req.the_document": "el documento",
    "req.R001": (
        "- Para {product}: les rogamos que nos envíen un documento que indique el país de "
        "origen, como una declaración del proveedor o un certificado de origen."
    ),
    "req.R002": (
        "- Para {product}: sus documentos indican orígenes distintos ({values}). Les rogamos "
        "que confirmen cuál es el correcto y nos envíen un documento que lo respalde."
    ),
    "req.R003": (
        "- Para {product}: les rogamos que confirmen el país donde se fabrica el producto y la "
        "dirección de la planta de fabricación."
    ),
    "req.R004": (
        "- Para {product}: los documentos nombran fabricantes distintos ({values}). Les "
        "rogamos que nos indiquen qué empresa fabrica el producto y dónde."
    ),
    "req.R005": (
        "- Les rogamos que nos envíen una tabla de equivalencias que confirme que nuestro "
        "{product} corresponde a su número de pieza {part}."
    ),
    "req.R006": "- Para {product}: les rogamos que nos envíen una versión actualizada de {file}.",
    "req.R006.covering": (
        "- Para {product}: {file} es válido del {start} al {end}. Les rogamos que nos envíen "
        "una declaración que cubra la(s) factura(s) del {dates}."
    ),
    "req.R007": (
        "- Para {product}: les rogamos que nos envíen una lista de materiales completa con el "
        "país de origen de cada componente ({file} deja algunos datos en blanco)."
    ),
    "req.R008": (
        "- Para {product}: la mercancía se envía desde {ship} y el origen declarado es "
        "{origin}. Les rogamos que nos indiquen dónde se fabrica el producto (planta y país)."
    ),
    "req.R009": (
        "- Les rogamos que nos envíen una copia más legible de {file}; parte del documento no "
        "se pudo leer con seguridad."
    ),
    "req.R010": (
        "- Para {product}: les rogamos que confirmen el país de origen y nos envíen un "
        "documento que lo respalde."
    ),
    "req.R011": (
        "- Para {product}: un documento nombra una planta de fabricación en {sites}, mientras "
        "que el origen declarado es {origin}. Les rogamos que nos expliquen dónde tiene lugar "
        "la última transformación sustancial y nos envíen un documento que lo respalde."
    ),
    "req.other": (
        "- Para {product}: les rogamos que nos envíen más información (referencia: {rule})."
    ),
    # -------------------------------------------------- API error messages
    "err.requirement_not_found": "Elemento de la lista no encontrado",
    "err.requirement_exists": "Este documento ya está en la lista.",
    "err.bad_doc_type": "Tipo de documento desconocido.",
    "err.nothing_to_request": "No hay nada que pedir a este proveedor.",
    "err.case_not_found": "No se encontró el caso",
    "err.flag_not_found": "No se encontró la alerta",
    "err.document_not_found": "No se encontró el documento",
    "err.extraction_not_found": "No se encontró el campo leído",
    "err.import_not_found": "No se encontró la importación",
    "err.match_not_found": "No se encontró la posible coincidencia",
    "err.product_not_found": "No se encontró el producto",
    "err.supplier_not_found": "No se encontró el proveedor",
    "err.workspace_not_found": "No se encontró el espacio de trabajo",
    "err.db_not_configured": "La base de datos no está configurada",
    "err.file_missing": "Falta el archivo guardado",
    "err.sign_in": "Inicie sesión para usar esta aplicación.",
    "err.access_code": "El código de acceso no es correcto.",
    "err.supplier_not_in_workspace": "No se encontró el proveedor en este espacio de trabajo.",
    "err.product_not_in_workspace": "No se encontró el producto en este espacio de trabajo.",
    "err.document_not_in_workspace": "No se encontró el documento en este espacio de trabajo.",
    "err.already_in_case": "Este documento pertenece a otro caso. Quítelo de allí primero.",
    "err.not_in_case": "Este documento no está añadido a este caso.",
    "err.period_incomplete": "Un periodo necesita fecha de inicio y de fin.",
    "err.period_order": "El periodo no puede terminar antes de empezar.",
    "err.case_has_decisions": (
        "Este caso tiene decisiones de revisión, así que no se puede eliminar. Archívelo."
    ),
    "err.case_title_mismatch": "Escriba el título exacto del caso para eliminarlo.",
    "err.not_demo": "Solo se puede restablecer un espacio de trabajo de demo.",
    "err.needs_correction": "Este valor no se entendió. Corríjalo en lugar de confirmarlo.",
    "err.value_required": "Una corrección necesita un valor.",
    "err.enter_value": "Escriba un valor.",
    "err.value_too_long": "El valor debe tener menos de {n} caracteres.",
    "err.country_value": "Escriba el nombre de un país o un código ISO de dos letras (p. ej., CN).",
    "err.date_value": "Escriba una fecha clara, por ejemplo 2026-08-03.",
    "err.eu_not_preferential": "«UE» solo vale para el origen preferencial. Escriba un país.",
    "err.origin_kind_value": "Escriba preferencial o no preferencial.",
    "err.bad_decision": "Use accept, dismiss o needs_info.",
    "err.note_required": "Explique por qué descarta la alerta (la nota es obligatoria).",
    "err.already_committed": "Esta importación ya se guardó.",
    "err.invalid_mapping": "La asignación de columnas no es válida.",
    "err.not_validated": "Envíe una asignación de columnas antes de guardar.",
    "err.conflict": "Los datos cambiaron desde la validación. Envíe la asignación de nuevo.",
    "err.file_empty": "El archivo está vacío.",
    "err.file_too_large": "El archivo ocupa más de {n} MB.",
    "err.not_pdf": "El archivo no es un PDF.",
    "err.too_many_pages": "El PDF tiene más de {n} páginas.",
    "err.no_pages": "El PDF no tiene páginas.",
    "err.page_chars": "Una página tiene más de {n} caracteres.",
    "err.password_pdf": "No se admiten PDF protegidos con contraseña.",
    "err.pdf_unreadable": "No se pudo leer el PDF.",
    "err.busy": "El servidor está leyendo otros archivos. Inténtelo de nuevo en un momento.",
    "err.timeout": "Leer el PDF tardó más de {n} segundos.",
    "err.memory": "El PDF necesita demasiada memoria para leerse.",
    "err.unpacked": "El PDF es demasiado grande al descomprimirlo.",
    "err.filter": "No se admiten PDF que usan el filtro {name}.",
    "err.too_much_text": "El PDF tiene demasiado texto.",
    "err.reuses": "El PDF reutiliza objetos incrustados demasiadas veces.",
    "err.invalid_request": "Solicitud no válida",
    "err.internal": "Algo falló en el servidor.",
    "err.rate_limited": "Demasiadas solicitudes. Espere un momento e inténtelo de nuevo.",
    "err.no_original_file": "Esta importación no tiene el archivo guardado. Vuelva a subirlo.",
    "err.too_big_to_correct": (
        "El archivo es demasiado grande para una copia corregida (más de {n} celdas)."
    ),
    "err.not_checked_yet": "Primero compruebe qué columna corresponde a cada campo.",
    "err.unreadable_copy": "No se pudo volver a abrir el archivo guardado.",
    # -------------------------------------------------- spreadsheet import issues (D-044)
    "imp.missing.country": "El país es obligatorio.",
    "imp.missing.supplier_code": "El código de proveedor es obligatorio.",
    "imp.missing.legal_name": "La razón social es obligatoria.",
    "imp.missing.hq_country": "El país de la sede está vacío.",
    "imp.missing.sku": "El SKU es obligatorio.",
    "imp.missing.name": "El nombre del producto es obligatorio.",
    "imp.invalid_country": "'{raw}' no es un país conocido.",
    "imp.country_converted": "'{raw}' se leyó como {code}.",
    "imp.unknown_role": "No se reconoce el tipo '{raw}'.",
    "imp.duns_format": "El DUNS debe tener 9 dígitos.",
    "imp.invalid_hs": "El código HS debe tener de 6 a 10 dígitos.",
    "imp.gtin_check_digit": "El dígito de control del GTIN es incorrecto.",
    "imp.invalid_relation": "Use manufactures, sells o distributes.",
    "imp.duplicate": "Igual que la fila {row}.",
    "imp.unknown_supplier": (
        "No hay ningún proveedor con este código; el producto se importa sin proveedor."
    ),
    # -------------------------------------------------- corrected copy of the file (D-044)
    "fix.written": "OriginIQ: su archivo decía “{before}”; se guardó como “{after}” ({why}).",
    "fix.why.country": "código de país",
    "fix.why.code": "códigos en mayúsculas",
    "fix.error": "OriginIQ, fila no guardada: {message}",
    "fix.warning": "OriginIQ, revise: {message}",
    "fix.formula": (
        "OriginIQ: esta celda tiene una fórmula, así que no se cambió. Valor que guardó "
        "OriginIQ: “{after}”."
    ),
    "fix.sheet.title": "OriginIQ",
    "fix.sheet.intro": (
        "Cambios y problemas que OriginIQ encontró en “{file}” el {date}. Amarillo: escrito "
        "en la forma estándar. Rojo: error, la fila no se guardó. Naranja: revise. Su "
        "archivo original no se modificó."
    ),
    "fix.sheet.none": "No se encontraron cambios ni problemas.",
    "fix.col.sheet": "Hoja",
    "fix.col.row": "Fila",
    "fix.col.column": "Columna",
    "fix.col.kind": "Qué",
    "fix.col.before": "En su archivo",
    "fix.col.after": "Guardado como",
    "fix.col.note": "Nota",
    "fix.kind.written": "Escrito en forma estándar",
    "fix.kind.error": "Error: fila no guardada",
    "fix.kind.warning": "Revise",
    "fix.kind.formula": "Fórmula: sin cambios",
    "fix.file_suffix": "corregido",
}

MESSAGES: dict[str, dict[str, str]] = {"en": EN, "es": ES}

# Rule name, description and suggested action in Spanish. The English lives on each
# Rule in app/rules/definitions.py.
RULE_TEXT_ES: dict[str, tuple[str, str, str]] = {
    "R001": (
        "Falta la declaración de origen",
        "Ningún documento del caso indica un país de origen.",
        "Pida al proveedor una declaración o un certificado de origen.",
    ),
    "R002": (
        "Orígenes declarados en conflicto",
        "Dos o más documentos declaran orígenes distintos para el producto.",
        "Pida al proveedor que explique la diferencia y compruebe qué documento está vigente.",
    ),
    "R003": (
        "Origen posiblemente deducido del país del proveedor",
        "El origen de sus datos de producto coincide con el país de la sede del proveedor y "
        "ninguna prueba de fabricación lo respalda.",
        "Consiga pruebas de fabricación; no trate el país de la sede como el origen.",
    ),
    "R004": (
        "Fabricante no coincide",
        "Los documentos nombran fabricantes distintos (después de limpiar los nombres).",
        "Confirme qué empresa fabrica los productos y cuál es un intermediario.",
    ),
    "R005": (
        "Identificador de producto no coincide",
        "Una referencia de un documento no coincide con ningún identificador del producto "
        "del caso.",
        "Confirme que el documento se refiere a este producto y no a una variante.",
    ),
    "R006": (
        "Documento caducado o desactualizado",
        "Una declaración o un certificado de origen no cubre las fechas de las facturas del "
        "caso, ha caducado en la fecha de verificación o (si no indica fecha de fin) supera "
        "la antigüedad máxima para su tipo.",
        "Pida una declaración que cubra las fechas de los envíos.",
    ),
    "R007": (
        "Lista de materiales incompleta",
        "A líneas de la lista de materiales les falta el origen o la cantidad del "
        "componente, o no hay líneas.",
        "Pida una lista de materiales completa.",
    ),
    "R008": (
        "País de envío distinto del origen declarado, sin pruebas de fabricación",
        "El país de envío es distinto del origen declarado y no se conoce ningún lugar de "
        "fabricación.",
        "Es normal en tránsito; verifique dónde se fabrican los productos.",
    ),
    "R009": (
        "Lectura de baja confianza sin revisar",
        "Un campo que usa una regla se leyó con baja confianza y nadie lo ha revisado.",
        "Revise el valor leído en la pantalla del documento.",
    ),
    "R010": (
        "Origen registrado sin respaldo en ningún documento",
        "Sus datos de producto registran un origen, los documentos declaran orígenes y "
        "ninguno declara el registrado.",
        "Compruebe cuál es correcto: corrija sus datos de producto o pregunte al proveedor "
        "por qué sus documentos dicen otra cosa.",
    ),
    "R011": (
        "Fabricado en un país, declarado en otro",
        "Un documento indica una planta de fabricación en un país, los documentos declaran "
        "origen en otro y no se conoce ninguna planta en el país declarado.",
        "Pregunte al proveedor dónde ocurre la última transformación sustancial y guarde la "
        "respuesta en el caso; puede ser correcto, pero hay que explicarlo.",
    ),
}
