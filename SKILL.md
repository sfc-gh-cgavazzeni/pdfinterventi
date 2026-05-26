---
name: genera-pdf-interventi
description: "Generate PDF documents for Gruppo CAP interventions from the GRUPPOCAP.PUBLIC.INTERVENTI table. Use when: user wants to create PDF reports for interventions, generate riscontro documents, export intervention data as PDF. Triggers: genera pdf, pdf intervento, riscontro pdf, modulo esecuzione prestazione, genera documento intervento, crea pdf intervento, esporta intervento."
---

# Genera PDF Interventi

Generates PDF documents matching the "Modulo esecuzione della prestazione" format used by Gruppo CAP, extracting data from the `GRUPPOCAP.PUBLIC.INTERVENTI` Snowflake table.

The PDF layout adapts based on TIPO_PRESTAZIONE:
- **Pronto Intervento**: Shows "Casi di Pericolo" table + "Dati Intervento" (chiamata/arrivo tecnico)
- **Other types** (Sopralluogo, Attivazione, Sostituzione, etc.): Shows "Dati Appuntamento" section

## Workflow

### Step 1: Determine Scope

Ask user what they need:

1. **Single record** - by Codice di Rintracciabilità
2. **All records** - generate PDFs for all interventions in the table

### Step 2: Generate PDF(s)

**For a single record:**
```bash
SNOWFLAKE_CONNECTION_NAME=<connection> uv run --project <SKILL_DIR> python <SKILL_DIR>/scripts/genera_pdf.py \
  --codice-rintracciabilita <CODICE> \
  --output <output_path.pdf>
```

**For all records:**
```bash
SNOWFLAKE_CONNECTION_NAME=<connection> uv run --project <SKILL_DIR> python <SKILL_DIR>/scripts/genera_pdf.py \
  --all \
  --output-dir <directory>
```

Replace `<SKILL_DIR>` with the absolute path to this skill directory.

### Step 3: Verify Output

Confirm the PDF(s) were generated and present the output path(s) to the user.

## Tools

### Script: genera_pdf.py

**Description**: Connects to Snowflake, reads from GRUPPOCAP.PUBLIC.INTERVENTI, and generates PDF(s).

**Usage:**
```bash
uv run --project <SKILL_DIR> python <SKILL_DIR>/scripts/genera_pdf.py [options]
```

**Arguments:**
- `--codice-rintracciabilita`: Generate PDF for a specific intervention (mutually exclusive with --all)
- `--all`: Generate PDFs for all interventions (mutually exclusive with --codice-rintracciabilita)
- `--output`: Output file path (used with --codice-rintracciabilita)
- `--output-dir`: Output directory (used with --all, default: current directory)

**Environment:**
- `SNOWFLAKE_CONNECTION_NAME`: Snowflake connection to use (default: "default")

## Stopping Points

- ✋ After Step 1: Confirm which records to generate

## Output

PDF file(s) in the "Modulo esecuzione della prestazione" format with:
- Header with "GRUPPO CAP" branding
- Dati prestazione section
- Casi di Pericolo table (Pronto Intervento only)
- Dati Intervento or Dati Appuntamento section
- Esitazione section
- Footer with CAP Holding spa details
