"""Message templates in English and Spanish (see app/i18n/__init__.py).

Placeholders use Python's str.format names: {file}, {count}. Every key must exist in
both languages with the same placeholders (tests/test_i18n.py checks this).
The English text is what the rules wrote before translation existed, word for word.
"""

EN: dict[str, str] = {
    # -------------------------------------------------- evidence notes
    "ev.no_origin_statement": "no origin statement found",
    "ev.no_documents": "no documents in the case",
    "ev.printed": " (printed “{shown}”)",
    "ev.claim.declares_origin": "{who} declares origin {value}{printed}",
    "ev.claim.records_origin": "{who} records origin {value}{printed}",
    "ev.claim.records_hq": "{who} records the supplier's head office in {value}{printed}",
    "ev.claim.names_manufacturer": "{who} names manufacturer {value}{printed}",
    "ev.claim.ships_from": "{who} ships from {value}{printed}",
    "ev.part_number": "part number “{part}”",
    "ev.product_record": "product {sku} record",
    "ev.valid_until": "valid until {valid_to}",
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
    "field.bom_line": "bom line",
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
    "r006.expired.title": "{file} expired on {valid_to}",
    "r006.expired.explanation": (
        "The document is valid until {valid_to}, before the case check date {check_date}."
    ),
    "r006.stale.title": "{file} is {age} months old",
    "r006.stale.explanation": (
        "The document is dated {issued}, {age} months before the check date; documents "
        "older than {max_age} months count as stale."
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
}

ES: dict[str, str] = {
    # -------------------------------------------------- evidence notes
    "ev.no_origin_statement": "no se encontró ninguna declaración de origen",
    "ev.no_documents": "no hay documentos en el caso",
    "ev.printed": " (impreso «{shown}»)",
    "ev.claim.declares_origin": "{who} declara origen {value}{printed}",
    "ev.claim.records_origin": "{who} registra origen {value}{printed}",
    "ev.claim.records_hq": "{who} registra la sede del proveedor en {value}{printed}",
    "ev.claim.names_manufacturer": "{who} indica como fabricante a {value}{printed}",
    "ev.claim.ships_from": "{who} envía desde {value}{printed}",
    "ev.part_number": "referencia «{part}»",
    "ev.product_record": "ficha del producto {sku}",
    "ev.valid_until": "válido hasta {valid_to}",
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
    "field.bom_line": "línea de la lista de materiales",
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
    "r006.expired.title": "{file} caducó el {valid_to}",
    "r006.expired.explanation": (
        "El documento es válido hasta el {valid_to}, antes de la fecha de verificación del "
        "caso ({check_date})."
    ),
    "r006.stale.title": "{file} tiene {age} meses",
    "r006.stale.explanation": (
        "El documento tiene fecha {issued}, {age} meses antes de la fecha de verificación; "
        "los documentos con más de {max_age} meses se consideran desactualizados."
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
        "Una declaración o un certificado de origen ha caducado o supera la antigüedad "
        "configurada.",
        "Pida una declaración vigente.",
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
}
