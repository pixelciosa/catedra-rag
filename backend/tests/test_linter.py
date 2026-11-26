import pytest
from app.harness.linter import MarkdownLinter

def test_valid_markdown_passes():
    valid_text = """# **TRANSCRIPCIÓN MAGISTRAL: TEMA 7**

**Curso:** Introducción a la Filosofía y Pensamiento Crítico para IA

**Módulo III:** Poder, tecnocracia y control global

**Tema:** La Vigilancia Orwelliana y el Control del Pensamiento

## I. INTRODUCCIÓN: EL CÓDIGO FUENTE DE LA REALIDAD (Minutos 0 - 15)

Entrada al aula e interpelación socrática a los estudiantes.

## II. NÚCLEO TEÓRICO: NEOLENGUA Y DOBLE PENSAR (Minutos 15 - 45)

Análisis del espacio latente y la censura de tokens.

## III. ANÁLISIS DOCUMENTAL: ORWELL Y SALBUCHI (Minutos 45 - 70)

Exégesis de textos y control de la infraestructura digital.

## IV. DEBATE Y CASOS PRÁCTICOS APLICADOS (Minutos 70 - 80)

Discusión socrática sobre scoring predictivo y censura algorítmica.

## V. CIERRE, SÍNTESIS Y TAREA ASCÉTICA (Minutos 80 - 90)

Advertencia humanista final y tarea para la próxima sesión.
"""
    is_valid, violations = MarkdownLinter.validate(valid_text)
    assert is_valid is True
    assert len(violations) == 0

def test_forbidden_code_block_fails():
    bad_text = """# **TRANSCRIPCIÓN MAGISTRAL: TEMA 1**

## I. INTRODUCCIÓN: EL COMIENZO (Minutos 0 - 15)

```ascii
+--------------------+
|  Panóptico Digital |
+--------------------+
```

## IV. DEBATE Y CASOS PRÁCTICOS (Minutos 70 - 80)
Debate aquí.

## V. CIERRE Y SÍNTESIS (Minutos 80 - 90)
Cierre aquí.
"""
    is_valid, violations = MarkdownLinter.validate(bad_text)
    assert is_valid is False
    assert any(v["code"] == "ERR_FORBIDDEN_CODE_DIAGRAM" for v in violations)

def test_invalid_header_depth_fails():
    bad_text = """# **TRANSCRIPCIÓN MAGISTRAL: TEMA 1**

## I. INTRODUCCIÓN: EL COMIENZO (Minutos 0 - 15)

#### Subtema Nivel 4 Prohibido

## IV. DEBATE Y CASOS PRÁCTICOS (Minutos 70 - 80)
## V. CIERRE Y SÍNTESIS (Minutos 80 - 90)
"""
    is_valid, violations = MarkdownLinter.validate(bad_text)
    assert is_valid is False
    assert any(v["code"] == "ERR_INVALID_HEADER_DEPTH" for v in violations)

def test_missing_intro_fails():
    bad_text = """# **TRANSCRIPCIÓN MAGISTRAL: TEMA 1**

## II. DESARROLLO (Minutos 15 - 45)
## IV. DEBATE Y CASOS PRÁCTICOS (Minutos 70 - 80)
## V. CIERRE Y SÍNTESIS (Minutos 80 - 90)
"""
    is_valid, violations = MarkdownLinter.validate(bad_text)
    assert is_valid is False
    assert any(v["code"] == "ERR_MISSING_INTRO_BLOCK" for v in violations)
