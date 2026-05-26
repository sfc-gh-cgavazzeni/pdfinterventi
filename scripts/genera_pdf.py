#!/usr/bin/env python3
"""
genera_pdf.py - Generate PDF documents for Gruppo CAP interventions.

Reads data from GRUPPOCAP.PUBLIC.INTERVENTI and generates a PDF
matching the original "Modulo esecuzione della prestazione" format.

Usage:
    uv run --project <SKILL_DIR> python <SKILL_DIR>/scripts/genera_pdf.py \
        --codice-rintracciabilita <CODICE> --output <output.pdf>
    
    uv run --project <SKILL_DIR> python <SKILL_DIR>/scripts/genera_pdf.py \
        --all --output-dir <directory>
"""

import argparse
import os
import sys

import snowflake.connector
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def get_connection():
    connection_name = os.environ.get("SNOWFLAKE_CONNECTION_NAME", "default")
    return snowflake.connector.connect(connection_name=connection_name)


def fetch_record(conn, codice_rintracciabilita):
    cur = conn.cursor(snowflake.connector.DictCursor)
    cur.execute(
        "SELECT * FROM GRUPPOCAP.PUBLIC.INTERVENTI WHERE CODICE_RINTRACCIABILITA = %s",
        (codice_rintracciabilita,),
    )
    row = cur.fetchone()
    cur.close()
    return row


def fetch_all_records(conn):
    cur = conn.cursor(snowflake.connector.DictCursor)
    cur.execute("SELECT * FROM GRUPPOCAP.PUBLIC.INTERVENTI")
    rows = cur.fetchall()
    cur.close()
    return rows


def is_pronto_intervento(tipo):
    return tipo and "Pronto Intervento" in tipo


def build_pdf(record, output_path):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleCenter",
        parent=styles["Heading1"],
        alignment=1,
        fontSize=16,
        spaceAfter=6,
    )
    section_style = ParagraphStyle(
        "SectionCenter",
        parent=styles["Heading2"],
        alignment=1,
        fontSize=14,
        textColor=colors.HexColor("#1a5276"),
        spaceAfter=4,
        spaceBefore=12,
    )
    field_style = ParagraphStyle(
        "Field", parent=styles["Normal"], fontSize=10, spaceAfter=2
    )
    bold_field_style = ParagraphStyle(
        "BoldField", parent=styles["Normal"], fontSize=10, spaceAfter=2
    )

    elements = []

    elements.append(Paragraph("<b>GRUPPO CAP</b>", title_style))
    elements.append(Spacer(1, 4 * mm))
    elements.append(
        Paragraph("Modulo esecuzione della prestazione", title_style)
    )
    elements.append(Spacer(1, 6 * mm))

    elements.append(Paragraph("Dati prestazione", section_style))
    elements.append(Spacer(1, 3 * mm))

    tipo = record.get("TIPO_PRESTAZIONE") or ""

    def add_field(label, value):
        if value:
            elements.append(
                Paragraph(f"<b>{label}:</b> {value}", field_style)
            )

    add_field("Tipo prestazione", tipo)

    if record.get("RAGIONE_SOCIALE"):
        add_field("Ragione Sociale", record["RAGIONE_SOCIALE"])
    if record.get("COGNOME_NOME_RECAPITO"):
        add_field("Cognome Nome Recapito", record["COGNOME_NOME_RECAPITO"])

    add_field("Tipologia d'uso", record.get("TIPOLOGIA_USO"))
    add_field("Codice di Rintracciabilità", record.get("CODICE_RINTRACCIABILITA"))
    add_field("Codice Utente", record.get("CODICE_UTENTE"))

    if not is_pronto_intervento(tipo):
        add_field("Codice PUF", record.get("CODICE_PUF"))
        add_field("Indirizzo PUF", record.get("INDIRIZZO_PUF"))
        add_field("Comune PUF", record.get("COMUNE_PUF"))
        add_field("Data Richiesta", record.get("DATA_RICHIESTA"))
        add_field("Data Esecuzione Prestazione", record.get("DATA_ESECUZIONE_PRESTAZIONE"))
    else:
        add_field(
            "Identificativo Punto Fornitura",
            record.get("IDENTIFICATIVO_PUNTO_FORNITURA"),
        )

    if is_pronto_intervento(tipo):
        elements.append(Spacer(1, 4 * mm))
        pericolo_data = [
            ["Casi di\nPericolo", "Fuoriuscita di acqua copiose, ovvero anche lievi\ncon pericolo di gelo", "SI" if record.get("CASO_PERICOLO_FUORIUSCITA_ACQUA") else ""],
            ["", "Alterazione delle caratteristiche di potabilità\ndell'acqua distribuita", "SI" if record.get("CASO_PERICOLO_ALTERAZIONE_POTABILITA") else ""],
            ["", "Guasto o occlusione di condotta o canalizzazione\nfognaria", "SI" if record.get("CASO_PERICOLO_GUASTO_CONDOTTA") else ""],
            ["", "Avvio di interventi di pulizia e spurgo a seguito di\nesondazioni e rigurgiti", "SI" if record.get("CASO_PERICOLO_PULIZIA_SPURGO") else ""],
            ["Altri casi", record.get("ALTRI_CASI") or "", ""],
        ]
        t = Table(pericolo_data, colWidths=[3 * cm, 10 * cm, 2 * cm])
        t.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("SPAN", (0, 0), (0, 3)),
                ]
            )
        )
        elements.append(t)

    if is_pronto_intervento(tipo):
        elements.append(Spacer(1, 6 * mm))
        elements.append(Paragraph("Dati Intervento", section_style))
        elements.append(Spacer(1, 3 * mm))
        add_field("Data e Ora Chiamata Telefonica", record.get("DATA_ORA_CHIAMATA_TELEFONICA"))
        add_field("Data e Ora Inizio Conversazione con Operatore", record.get("DATA_ORA_INIZIO_CONVERSAZIONE"))
        add_field("Data e ora Arrivo del Tecnico sul luogo di Chiamata", record.get("DATA_ORA_ARRIVO_TECNICO"))
    else:
        elements.append(Spacer(1, 6 * mm))
        elements.append(Paragraph("Dati Appuntamento", section_style))
        elements.append(Spacer(1, 3 * mm))
        add_field("Codice Appuntamento", record.get("CODICE_APPUNTAMENTO"))
        add_field("Prima Data e Ora Proposta", record.get("PRIMA_DATA_ORA_PROPOSTA"))
        add_field("Data Decorrenza Prestazione", record.get("DATA_DECORRENZA_PRESTAZIONE"))
        add_field("Data e Ora Proposta dal Cliente", record.get("DATA_ORA_PROPOSTA_CLIENTE"))
        add_field("Data e Ora Effettiva", record.get("DATA_ORA_EFFETTIVA"))
        add_field("Data e ora disdetta", record.get("DATA_ORA_DISDETTA"))
        add_field("Causa della Disdetta", record.get("CAUSA_DISDETTA"))
        add_field("Eventuale Assenza Utente", record.get("EVENTUALE_ASSENZA_UTENTE"))
        add_field("Data ricontatto", record.get("DATA_RICONTATTO"))

    elements.append(Spacer(1, 6 * mm))
    elements.append(Paragraph("Esitazione", section_style))
    elements.append(Spacer(1, 3 * mm))
    add_field("Esito", record.get("ESITO"))
    add_field("Causale", record.get("CAUSALE"))
    add_field("Dettaglio Esito", record.get("DETTAGLIO_ESITO"))
    add_field("Tecnico che ha eseguito la prestazione", record.get("TECNICO"))

    elements.append(Spacer(1, 20 * mm))
    footer_style = ParagraphStyle(
        "Footer", parent=styles["Normal"], fontSize=7, textColor=colors.grey
    )
    elements.append(
        Paragraph(
            "CAP Holding spa - Via Rimini 38, 20142 Milano - Tel 02 825021 - "
            "PEC: capholding@legalmail.it - www.gruppocap.it",
            footer_style,
        )
    )

    doc.build(elements)
    print(f"PDF generato: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Genera PDF per interventi Gruppo CAP"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--codice-rintracciabilita",
        help="Codice di rintracciabilità dell'intervento",
    )
    group.add_argument(
        "--all", action="store_true", help="Genera PDF per tutti gli interventi"
    )
    parser.add_argument("--output", help="Path del file PDF di output (singolo record)")
    parser.add_argument(
        "--output-dir",
        default=".",
        help="Directory di output per --all (default: current dir)",
    )
    args = parser.parse_args()

    conn = get_connection()
    try:
        if args.all:
            records = fetch_all_records(conn)
            if not records:
                print("Nessun record trovato nella tabella INTERVENTI.")
                sys.exit(1)
            os.makedirs(args.output_dir, exist_ok=True)
            for rec in records:
                codice = rec["CODICE_RINTRACCIABILITA"]
                filename = f"RISCONTRO_{codice}.pdf"
                path = os.path.join(args.output_dir, filename)
                build_pdf(rec, path)
            print(f"\nGenerati {len(records)} PDF in: {args.output_dir}")
        else:
            record = fetch_record(conn, args.codice_rintracciabilita)
            if not record:
                print(
                    f"Record non trovato per codice: {args.codice_rintracciabilita}"
                )
                sys.exit(1)
            output = args.output or f"RISCONTRO_{args.codice_rintracciabilita}.pdf"
            build_pdf(record, output)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
