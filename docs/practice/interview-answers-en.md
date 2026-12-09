# Interview answers — practice case 1 (English)

Model answers to the five questions from step 10, built from the owner's own answers
on 2026-12-09 and corrected. Every claim here is implemented and was seen in the
practice. Say them in your own words; do not memorise them word for word.

Shape that works for any "tell me about your project" question:
**problem → how it works (steps) → key idea → real example.**

---

## 1. "Walk me through your tool in two minutes."

> "Picture this: a customer asks which country a hydraulic hose you buy comes from.
> Your ERP says Portugal, but the supplier's paperwork says Turkey. OriginIQ collects
> the evidence and finds those contradictions.
>
> It works in four steps. First, you import the ERP spreadsheets, suppliers and
> products. Every row is validated, and you get your own file back with notes: what
> it fixed on its own, like 'Portugal' to PT, and what a person has to decide, like a
> duplicated supplier code. Second, you upload the supplier's PDFs (invoice, origin
> declaration, certificate of origin) and it extracts the fields, each with its page
> and a confidence level. Third, you open a case for one supplier and one product,
> and nine versioned rules compare every source. Each flag says which rule fired,
> with which values, in which document. Fourth, a person reviews and decides every
> flag, and you get a report where everything is traceable.
>
> The key idea: the tool never decides the legal origin. It organises the evidence;
> a person decides. In my practice case it showed that the ERP held the
> distributor's country instead of the factory's. I fixed it in the spreadsheet,
> re-imported it, and the flag resolved."

## 2. "Why doesn't your system decide the country of origin?"

> "For three reasons. First, origin is a legal decision. It depends on where the last
> substantial transformation happened, and for preferential origin, on rules about
> the components. That needs expert judgement.
>
> Second, the company carries the liability. If the origin declared to customs is
> wrong, the company pays penalties and back duties, so that sign-off has to belong
> to a person. In OriginIQ every decision is stored with a name, a date and a note.
>
> Third, sources can agree and still not be enough. In my practice case the ERP said
> Portugal because someone recorded the distributor's country, and the documents
> said Turkey. But even once everything said Turkey, the certificate used the
> manufacturer's part number, and no document linked it to ours. If the tool decided
> on its own, that gap would stay hidden. So OriginIQ organises the evidence, points
> out the contradictions and leaves the decision to a person."

## 3. "What happens if the PDF reader gets something wrong?"

> "It will happen, and the system is built for it. Every field it reads carries a
> confidence level that explains how it was read: 0.95 when the value sits right
> next to its label, 0.40 when it found text it could not understand. Below 0.80 the
> field is marked for review, and a rule turns it into a flag on the case so it
> cannot slip through.
>
> A person can confirm, correct or reject each field. A correction keeps the new
> value together with the original reading, who changed it and when. A rejected
> field is no longer used in the analysis. And because every value links to the
> exact text in the PDF, you can also catch a mistake read with high confidence.
>
> In my practice case the declaration said 'Republic of Türkiye' and the reader did
> not recognise it. It came out at 0.40; I corrected it to TR, re-ran the analysis
> and the flag resolved."

Note: confidence (how a value was read from the PDF) is not similarity (how close a
name is to a saved supplier). Do not mix them.

## 4. "How do you know where each flag comes from?"

> "Each flag carries its own explanation. It stores the rule that created it and its
> version, the exact values the rule used, and the evidence: document, page and the
> position of the text, which opens highlighted in one click. The rules are fixed,
> versioned functions with no AI, so anyone can repeat the reasoning from those
> values.
>
> It also keeps the flag's history: when it appeared, when it resolved, and every
> human decision with name, date and note. Nothing is deleted. A test checks that
> every flag in the demo cases traces back to its sources.
>
> For example, in my practice case flag R003 said: 'the ERP origin, PT, is the same
> as the supplier's head-office country, PT, but the declaration says the factory is
> in TR', and one click opened the declaration with that line highlighted."

## 5. "What would you do with a supplier who doesn't reply?"

> "First, I don't mark anything as resolved. The flag stays on 'needs more
> information' and the case stays open, so nobody thinks it is done.
>
> Second, I keep a record. OriginIQ stores when each document was requested.
>
> Third, I follow a plan: a reminder with a deadline, then I escalate to our buyer,
> and if the supplier is a distributor I ask the manufacturer directly. In the
> meantime I act on the risk: if I can't prove the origin, I don't claim the
> preferential duty rate. And I watch the deadlines: in my practice case the
> declaration expired in 51 days, and the tool already showed it as 'expires soon'.
>
> If there is still no answer, it becomes a business decision about the supplier."

Be honest: OriginIQ records when something was requested and flags expiring
documents, but it does not send reminders. That is a listed idea, not built.

---

## Useful vocabulary

| Spanish | English |
|---|---|
| país de origen | country of origin |
| país de envío | country of dispatch / ship-from country |
| fabricante | manufacturer |
| distribuidor | distributor |
| sede | head office / headquarters |
| declaración de origen del proveedor | supplier's declaration of origin |
| certificado de origen | certificate of origin |
| tabla de equivalencias | cross-reference / equivalence table |
| datos maestros | master data |
| arancel preferencial | preferential duty rate |
| transformación sustancial | substantial transformation |
| trazabilidad | traceability |
| registro de auditoría | audit trail |
