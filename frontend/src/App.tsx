import { useState, useEffect, useRef } from 'react';
import { marked } from 'marked';
import { 
  CheckCircle2, 
  FileText, 
  Database, 
  ShieldCheck, 
  Sparkles,
  PanelLeftClose,
  PanelLeftOpen,
  ChevronDown,
  ChevronUp,
  Columns,
  BookOpen,
  Edit3,
  BookmarkCheck,
  AlertTriangle,
  RefreshCw,
  BarChart3,
  Hash,
  Quote,
  Clock,
  Layers,
  Save
} from 'lucide-react';

// Configurar marked para envolver tablas automáticamente en .table-responsive
const customRenderer = new marked.Renderer();
customRenderer.table = function (header: string, body: string) {
  return `<div class="table-responsive"><table><thead>${header}</thead><tbody>${body}</tbody></table></div>`;
};
marked.setOptions({ renderer: customRenderer });

interface Topic {
  number: number;
  title: string;
  subtopics: string[];
}

interface TopicStatus {
  label: string;
  className: string;
  filename?: string | null;
}

const TEMARIO_TOPICS: Topic[] = [
  { number: 1, title: "La Filosofía como Modo de Vida y no solo Teoría", subtopics: ["Vidas de filósofos ilustres (Diógenes Laercio)", "Bios theoretikos vs utilidad técnica", "Sócrates: ¿Por qué programamos lo que programamos?"] },
  { number: 2, title: "Metafísica de la Voluntad vs. El Intelecto Maquinal", subtopics: ["Schopenhauer: Sobre la voluntad en la naturaleza", "Prius (Voluntad) vs Posterius (Intelecto)", "Crítica al materialismo del silicio"] },
  { number: 3, title: "Antropología Cristiana: El Hombre como Imago Dei", subtopics: ["Dignidad intrínseca vs funcionalismo biológico", "Boecio y Mounier: Persona vs Dato", "Libre albedrío y erosión algorítmica"] },
  { number: 4, title: "La Mentira Estadística y la Ilusión de Objetividad", subtopics: ["Darrell Huff: Cómo mentir con estadísticas", "Manipulación de gráficos y muestras", "Sesgo de confirmación"] },
  { number: 5, title: "Los Límites Lógicos de la Razón Algorítmica", subtopics: ["Teoremas de Gödel", "Alan Turing y el problema de la parada", "Paradoja de Polanyi: Sabemos más de lo que podemos decir"] },
  { number: 6, title: "El Sistema del 'World Government' y la Post-Política", subtopics: ["Adrian Salbuchi: El cerebro del mundo", "Lingua Franca tecnológica", "Sustitución del estadista por el administrador"] },
  { number: 7, title: "La Vigilancia Orwelliana y el Control del Pensamiento", subtopics: ["George Orwell (1984): La Neolengua y restricción del pensamiento", "El Doble pensar en la IA generativa", "El Panóptico Digital: Telepantalla y scoring social"] },
  { number: 8, title: "El Hedonismo de Huxley como Herramienta de Dominio", subtopics: ["Un mundo feliz: Hipnopedia y servidumbre voluntaria", "El Soma moderno: Dopamina algorítmica", "Pérdida del dolor como deshumanización"] },
  { number: 9, title: "Entropía y los Límites Físicos de la Información", subtopics: ["Jeremy Rifkin: Ley de la entropía", "El Mundo Invernadero y costo de datacenters", "Falacia del crecimiento infinito"] },
  { number: 10, title: "La Desigualdad en la Jungla del Capitalismo de Datos", subtopics: ["Salbuchi: Bienvenidos a la Jungla", "Extractivismo de datos y feudalismo digital", "Brecha entre dueños del algoritmo y masa prescindible"] },
  { number: 11, title: "La Ingeniería del Comportamiento (Skinner y la IA)", subtopics: ["Conductismo y Caja de Skinner en UI/UX", "IA predictiva y perfilado psicométrico", "Arquitectura del Nudge"] },
  { number: 12, title: "Estoicismo frente al Caos Digital", subtopics: ["Marco Aurelio: Fortaleza mental en tiempos de cambio", "La Ciudadela Interior y Hegemonikon", "Ética de la atención"] },
  { number: 13, title: "Estrategias de Resistencia y Acción Noviolenta", subtopics: ["Gene Sharp: De la dictadura a la democracia", "Debilitar pilares de apoyo del control autocrático", "Desobediencia algorítmica y soberanía de datos"] },
  { number: 14, title: "El Transhumanismo y la Crítica al 'Homo Deus'", subtopics: ["Ideología de la Singularidad", "Günther Anders y la obsolescencia del hombre", "Defensa de la finitud humana"] },
  { number: 15, title: "Ética en el Diseño y Justicia Algorítmica", subtopics: ["Alineación de valores", "Transparencia y Explicabilidad (XAI)", "Diseño orientado a la virtud"] },
  { number: 16, title: "Hacia un Humanismo Integral en el Mundo Post-AI", subtopics: ["El ingeniero de IA como custodio de la humanidad", "Tecnología al servicio de la Creación", "Síntesis final: Ciudad de Dios vs Matrix"] }
];

export default function App() {
  const [selectedTopic, setSelectedTopic] = useState<Topic>(TEMARIO_TOPICS[6]); // Tema 7 por defecto
  const [activeTab, setActiveTab] = useState<'editor' | 'catalog'>('editor');
  const [markdownContent, setMarkdownContent] = useState<string>('');
  const [savedContent, setSavedContent] = useState<string>(''); // texto tal como está en disco
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const hasUnsavedChanges = markdownContent !== savedContent;
  const selectedNumberRef = useRef<number>(TEMARIO_TOPICS[6].number);
  const [topicsStatusMap, setTopicsStatusMap] = useState<Record<number, TopicStatus>>({});
  const [isLoadingTopic, setIsLoadingTopic] = useState<boolean>(true);
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  const [isValidating, setIsValidating] = useState<boolean>(false);
  const [isIngesting, setIsIngesting] = useState<boolean>(false);
  const [sourcesCatalog, setSourcesCatalog] = useState<string>('');
  
  // Estados de Colapso y Modos de Vista
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState<boolean>(false);
  const [viewMode, setViewMode] = useState<'split' | 'preview' | 'editor'>('split');
  const [isHarnessCollapsed, setIsHarnessCollapsed] = useState<boolean>(false);
  const [harnessTab, setHarnessTab] = useState<'stats' | 'linter' | 'factcheck' | 'logs'>('stats');

  const [logs, setLogs] = useState<string[]>([
    "[SISTEMA INICIALIZADO]: Arnés Cátedra-AI-Lesson-Engine en línea.",
    "[CONECTADO]: NVIDIA NIM (Inferencia Activa).",
    "[RAG READY]: 4,042 fragmentos vectorizados en ChromaDB."
  ]);
  
  // Auditoría
  const [auditResult, setAuditResult] = useState<any>({
    format_valid: true,
    format_summary: "Sin auditoría ejecutada todavía.",
    fact_valid: true,
    fact_summary: "Sin auditoría ejecutada todavía.",
    can_publish: false
  });

  const addLog = (msg: string) => {
    setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}]: ${msg}`]);
  };

  // Cargar catálogo inicial y estado de temas
  useEffect(() => {
    loadCatalog();
    refreshTopicsStatus();
    loadTopicContent(TEMARIO_TOPICS[6]);
  }, []);

  // Aviso del navegador al recargar o cerrar con cambios sin guardar
  useEffect(() => {
    if (!hasUnsavedChanges) return;
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = '';
    };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [hasUnsavedChanges]);

  // Pide confirmación antes de reemplazar un texto editado y no guardado
  const confirmDiscard = () =>
    !hasUnsavedChanges ||
    window.confirm(`Hay cambios sin guardar en el Tema ${selectedTopic.number}.\n\n¿Quieres descartarlos?`);

  // Muestra un texto que ya está guardado en el servidor
  const showSavedContent = (content: string) => {
    setMarkdownContent(content);
    setSavedContent(content);
  };

  const loadCatalog = () => {
    fetch(`/api/catalog?t=${Date.now()}`)
      .then(res => res.json())
      .then(data => setSourcesCatalog(data.raw_markdown))
      .catch(() => {});
  };

  const refreshTopicsStatus = () => {
    fetch(`/api/lessons/status?t=${Date.now()}`)
      .then(res => {
        if (!res.ok) {
          throw new Error(`HTTP status ${res.status}`);
        }
        return res.json();
      })
      .then(data => {
        setTopicsStatusMap(data);
      })
      .catch((err) => {
        console.error("⚠️ Error cargando estados de temas:", err);
      });
  };

  // Obtener estado dinámico del tema (seguro contra llaves numéricas/cadenas)
  const getTopicStatus = (topicNum: number): TopicStatus => {
    // En JS las claves de un objeto son siempre strings: [5] y ["5"] leen lo mismo
    const status = topicsStatusMap[topicNum];
    if (status) {
      return status;
    }
    return { label: 'PENDIENTE', className: 'badge-pending' };
  };

  // Función para cambiar de tema con Preloader inmediato
  const handleSelectTopic = (topic: Topic) => {
    if (selectedTopic.number === topic.number && !isLoadingTopic) return;
    if (selectedTopic.number !== topic.number && !confirmDiscard()) return;
    selectedNumberRef.current = topic.number;
    setIsLoadingTopic(true);
    setSelectedTopic(topic);
    loadTopicContent(topic);
  };

  const loadTopicContent = (topic: Topic) => {
    setIsLoadingTopic(true);
    fetch(`/api/lessons/active/${topic.number}?t=${Date.now()}`)
      .then(res => res.json())
      .then(data => {
        if (data.content) {
          showSavedContent(data.content);
          setAuditResult({
            format_valid: data.format_valid,
            format_violations: data.format_violations || [],
            format_summary: data.format_summary,
            fact_valid: data.fact_valid,
            citation_results: data.citation_results || [],
            fact_summary: data.fact_summary,
            can_publish: data.can_publish
          });
          const tag = data.is_published ? "PUBLICADA" : data.can_publish ? "APROBADA" : "EN CURSO";
          addLog(`Cargado Tema ${topic.number}: ${data.char_count} caracteres, ${data.word_count} palabras (${tag}).`);
        }
      })
      .catch(() => {
        const template = `# **TRANSCRIPCIÓN MAGISTRAL: TEMA ${topic.number}**

**Curso:** Introducción a la Filosofía y Pensamiento Crítico para IA

**Tema:** ${topic.title}

## I. INTRODUCCIÓN: EL CÓDIGO FUENTE DE LA REALIDAD (Minutos 0 - 15)

(Entrada al aula e interpelación socrática a los estudiantes).

## II. NÚCLEO TEÓRICO Y CONCEPTUAL (Minutos 15 - 45)

* Concepto principal 1
* Concepto principal 2

## III. ANÁLISIS DOCUMENTAL Y CRÍTICA (Minutos 45 - 70)

Exégesis de textos y análisis crítico.

## IV. CASOS PRÁCTICOS Y DEBATE APLICADO (Minutos 70 - 80)

Casos de estudio para deliberación ética en prosa continua.

## V. CONCLUSIÓN, SÍNTESIS Y TAREA DE PENSAMIENTO (Minutos 80 - 90)

Síntesis y lectura preparatoria.`;
        showSavedContent(template);
      })
      .finally(() => {
        setIsLoadingTopic(false);
        refreshTopicsStatus();
      });
  };

  // Manejador de Ingestión
  const handleIngest = async () => {
    setIsIngesting(true);
    addLog("Iniciando ingestión y chunking semántico de PDFs y videos...");
    try {
      const res = await fetch('/api/ingest', { method: 'POST' });
      const data = await res.json();
      addLog(`✅ Ingestión completada: ${data.total_chunks_indexed} fragmentos vectorizados (${data.pdfs_indexed} PDFs, ${data.youtube_indexed} Videos).`);
      loadCatalog();
    } catch (e: any) {
      addLog(`❌ Error en ingestión: ${e.message}`);
    } finally {
      setIsIngesting(false);
    }
  };

  // Manejador de Auditoría Fáctica y Formato (Acepta texto explícito o estado)
  const handleValidate = async (explicitText?: string) => {
    const textToValidate = explicitText || markdownContent;
    setIsValidating(true);
    addLog("Ejecutando linter sintáctico de formato y auditoría de citas contra RAG...");
    try {
      const res = await fetch('/api/lessons/validate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ markdown_text: textToValidate })
      });
      const data = await res.json();
      setAuditResult(data);
      if (data.can_publish) {
        addLog("✅ AUDITORÍA CERTIFICADA: 100% de cumplimiento en formato H1-H3, sin código ASCII y citas fidedignas.");
      } else {
        addLog("⚠️ AUDITORÍA CON OBSERVACIONES: Se detectaron citas no confirmadas o infracciones.");
      }
      refreshTopicsStatus();
    } catch (e: any) {
      addLog(`❌ Error en auditoría: ${e.message}`);
    } finally {
      setIsValidating(false);
    }
  };

  // Manejador de Generación con Arnés
  const handleGenerate = async () => {
    if (!confirmDiscard()) return;
    const topicNumber = selectedTopic.number;
    setIsGenerating(true);
    addLog(`🏛️ Invocando Arnés de Orquestación para Tema ${selectedTopic.number}: ${selectedTopic.title}...`);
    try {
      const res = await fetch('/api/lessons/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          theme_number: selectedTopic.number,
          theme_title: selectedTopic.title,
          subtopics: selectedTopic.subtopics
        })
      });
      const data = await res.json();
      if (data.content) {
        addLog(`✅ Guion magistral de 90 minutos generado: ${data.content.length} caracteres.`);
        // Si mientras tanto se cambió de tema, el texto no debe aparecer en otro editor
        if (selectedNumberRef.current === topicNumber) {
          showSavedContent(data.content);
          handleValidate(data.content);
        }
      }
    } catch (e: any) {
      addLog(`❌ Error en generación: ${e.message}`);
    } finally {
      setIsGenerating(false);
      refreshTopicsStatus();
    }
  };

  // Guarda el texto editado como borrador del tema
  const handleSave = async () => {
    const topicNumber = selectedTopic.number;
    const content = markdownContent;
    setIsSaving(true);
    try {
      const res = await fetch(`/api/lessons/draft/${topicNumber}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content })
      });
      if (!res.ok) {
        throw new Error(res.status === 422 ? 'no se puede guardar un texto vacío' : `Error ${res.status}`);
      }
      const data = await res.json();
      if (selectedNumberRef.current === topicNumber) {
        setSavedContent(content);
        setAuditResult(data);
      }
      addLog(`💾 Borrador del Tema ${topicNumber} guardado (${content.length} caracteres).`);
      refreshTopicsStatus();
    } catch (e: any) {
      addLog(`❌ Error al guardar: ${e.message}`);
      alert(`No se guardó el borrador: ${e.message}`);
    } finally {
      setIsSaving(false);
    }
  };

  // Manejador de Publicación Oficial con Confirmación de Usuario
  const handlePublish = async () => {
    const confirmed = window.confirm(
      `🏛️ ¿Confirmas la aprobación y publicación oficial de la lección magistral?\n\nTema ${selectedTopic.number}: ${selectedTopic.title}\n\nEsta acción archivará la versión definitiva en /lessons/published/ y registrará la entrada oficial en CHANGELOG.md.`
    );
    if (!confirmed) {
      addLog("ℹ️ Publicación cancelada por el usuario.");
      return;
    }

    try {
      const slug = selectedTopic.title.toLowerCase().replace(/[^a-z0-9]+/g, '_');
      const res = await fetch('/api/lessons/publish', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          theme_number: selectedTopic.number,
          theme_slug: slug,
          content: markdownContent,
          version: "v1.0.0",
          summary: `Publicación aprobada por el usuario para el Tema ${selectedTopic.number}`
        })
      });
      const data = await res.json();
      if (!res.ok) {
        const detail = data.detail || {};
        const reason = [detail.message || `Error ${res.status}`, detail.format_valid === false ? detail.format_summary : '', detail.fact_valid === false ? detail.fact_summary : ''].filter(Boolean).join('\n');
        addLog(`❌ ${reason}`);
        alert(detail.message || 'No se pudo publicar la lección.');
        return;
      }
      addLog(`🏛️ LECCIÓN PUBLICADA: ${data.filename} archivada y registrada en CHANGELOG.md.`);
      alert(`¡Lección archivada y publicada exitosamente como ${data.filename}!`);
      loadTopicContent(selectedTopic);
      refreshTopicsStatus();
    } catch (e: any) {
      addLog(`❌ Error al publicar: ${e.message}`);
    }
  };

  // Cálculo en vivo de estadísticas de la lección activa
  const computeLessonStats = (text: string) => {
    const chars = text.length;
    const words = text.trim() ? text.trim().split(/\s+/).filter(Boolean).length : 0;
    const lines = text.split('\n');
    
    const h1Titles = lines.filter(l => /^#\s+/.test(l.trim()));
    const h2Titles = lines.filter(l => /^##\s+/.test(l.trim()));
    const h3Subtitles = lines.filter(l => /^###\s+/.test(l.trim()));
    
    const totalTitles = h1Titles.length + h2Titles.length;
    const totalSubtitles = h3Subtitles.length;
    
    // Citas canónicas RAG [Autor_Obra_Pág/Min]
    const canonicalCitations = text.match(/\[[A-Za-z0-9_ -]+(?:Pag|Min|Cap|Pág|Capítulo|Talks)[^\]]*\]/g) || [];
    // Citas entrecomilladas textuales
    const quotes = text.match(/["“][^"”]{6,}["”]/g) || [];
    const blockquotes = lines.filter(l => /^>\s+/.test(l.trim()));
    const totalCitations = canonicalCitations.length + quotes.length + blockquotes.length;
    
    // Estimación de tiempo para exposición oral (~130 palabras por minuto)
    const estimatedMinutes = Math.round(words / 130);
    
    let lengthStatus = 'INSUFICIENTE (<35k)';
    let lengthClass = 'badge-warning';
    if (chars >= 35000 && chars <= 42000) {
      lengthStatus = 'CALIBRADA (35k-42k)';
      lengthClass = 'badge-success';
    } else if (chars > 42000) {
      lengthStatus = 'EXTENSA (>42k)';
      lengthClass = 'badge-pending';
    }

    return {
      chars,
      words,
      h1Count: h1Titles.length,
      h2Count: h2Titles.length,
      totalTitles,
      totalSubtitles,
      h1Titles,
      h2Titles,
      h3Subtitles,
      canonicalCitations,
      quotes,
      blockquotes,
      totalCitations,
      estimatedMinutes,
      lengthStatus,
      lengthClass
    };
  };

  const currentTopicStatus = getTopicStatus(selectedTopic.number);
  const lessonStats = computeLessonStats(markdownContent);

  return (
    <div className="app-container">
      {/* Top Navigation */}
      <header className="top-navbar">
        <div className="brand-title">
          <button 
            className="btn-icon"
            onClick={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
            title={isSidebarCollapsed ? "Mostrar barra lateral" : "Ocultar barra lateral"}
            style={{ marginRight: 4 }}
          >
            {isSidebarCollapsed ? <PanelLeftOpen size={17} /> : <PanelLeftClose size={17} />}
          </button>
          
          <span style={{ fontSize: '1.4rem' }}>🏛️</span>
          <div>
            <h1>Cátedra-AI-Lesson-Engine</h1>
          </div>
          <span className="brand-badge">Harness v1.0</span>
        </div>

        <div className="navbar-actions">
          <div className="status-pill">
            <span className="status-dot"></span>
            <span>NVIDIA NIM: Inferencia Activa</span>
          </div>

          <button 
            className="btn btn-secondary"
            onClick={handleIngest}
            disabled={isIngesting}
          >
            <Database size={15} />
            {isIngesting ? "Indexando..." : "Re-Indexar RAG"}
          </button>

          <button 
            className="btn btn-success"
            onClick={handlePublish}
          >
            <ShieldCheck size={16} />
            Publicar Lección
          </button>
        </div>
      </header>

      {/* Main Layout */}
      <div className="main-layout">
        {/* Sidebar colapsable */}
        <aside className={`sidebar ${isSidebarCollapsed ? 'collapsed' : ''}`}>
          {/* Vistas de Plataforma PRIMERO en la parte superior */}
          <div className="sidebar-section">
            <div className="sidebar-title">
              <span>📁 Vistas de Plataforma</span>
            </div>
            <div 
              className={`topic-item ${activeTab === 'editor' ? 'active' : ''}`}
              onClick={() => setActiveTab('editor')}
            >
              <FileText size={16} />
              <span className="topic-name" style={{ marginLeft: 8 }}>Editor Magistral</span>
            </div>
            <div 
              className={`topic-item ${activeTab === 'catalog' ? 'active' : ''}`}
              onClick={() => { setActiveTab('catalog'); loadCatalog(); }}
            >
              <Database size={16} />
              <span className="topic-name" style={{ marginLeft: 8 }}>Fuentes RAG</span>
            </div>
          </div>

          {/* Temario visible ÚNICAMENTE cuando el Editor Magistral está activo */}
          {activeTab === 'editor' && (
            <div className="sidebar-section">
              <div className="sidebar-title">
                <span>📚 Temario (16 Temas)</span>
              </div>
              {TEMARIO_TOPICS.map((topic) => {
                const status = getTopicStatus(topic.number);
                return (
                  <div 
                    key={topic.number}
                    className={`topic-item ${selectedTopic.number === topic.number && activeTab === 'editor' ? 'active' : ''}`}
                    onClick={() => handleSelectTopic(topic)}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                      <div className="topic-number">TEMA {topic.number}</div>
                      <span className={`topic-badge ${status.className}`}>
                        {status.label}
                      </span>
                    </div>
                    <div className="topic-name">{topic.title}</div>
                  </div>
                );
              })}
            </div>
          )}
        </aside>

        {/* Workspace Central */}
        <main className="workspace">
          {activeTab === 'editor' && (
            <>
              {/* Control Bar */}
              <div className="control-bar">
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, minWidth: 0 }}>
                  <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent-gold)', fontWeight: 'bold' }}>
                    Tema {selectedTopic.number}:
                  </span>
                  <span style={{ fontWeight: 600, color: '#f8fafc', fontSize: '0.92rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {selectedTopic.title}
                  </span>
                  
                  {/* Badge dinámico de estado en cabecera */}
                  {currentTopicStatus.label === 'PUBLICADA' && (
                    <span className="header-badge badge-published">
                      <BookmarkCheck size={13} /> Lección Publicada
                    </span>
                  )}
                  {currentTopicStatus.label === 'APROBADA' && (
                    <span className="header-badge badge-success">
                      <BookmarkCheck size={13} /> Lección Aprobada
                    </span>
                  )}
                  {currentTopicStatus.label === 'EN REVISIÓN' && (
                    <span className="header-badge badge-warning">
                      <AlertTriangle size={13} /> En Revisión de Citas
                    </span>
                  )}
                  {currentTopicStatus.label === 'EN CURSO' && (
                    <span className="header-badge badge-current">
                      <Sparkles size={13} /> Lección En Curso
                    </span>
                  )}
                  {currentTopicStatus.label === 'PENDIENTE' && (
                    <span className="header-badge badge-pending">
                      Pendiente de Redacción
                    </span>
                  )}
                </div>

                {/* View Mode Toggle: Split / Full Preview / Full Editor */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexShrink: 0 }}>
                  <div className="view-mode-group">
                    <button 
                      className={`view-mode-btn ${viewMode === 'split' ? 'active' : ''}`}
                      onClick={() => setViewMode('split')}
                      title="Vista dividida (Editor y Lectura)"
                    >
                      <Columns size={14} />
                      <span>Dividido</span>
                    </button>
                    <button 
                      className={`view-mode-btn ${viewMode === 'preview' ? 'active' : ''}`}
                      onClick={() => setViewMode('preview')}
                      title="Modo Lectura Inmersivo (Máximo espacio)"
                    >
                      <BookOpen size={14} />
                      <span>Lectura</span>
                    </button>
                    <button 
                      className={`view-mode-btn ${viewMode === 'editor' ? 'active' : ''}`}
                      onClick={() => setViewMode('editor')}
                      title="Modo Solo Editor"
                    >
                      <Edit3 size={14} />
                      <span>Editor</span>
                    </button>
                  </div>

                  <button 
                    className="btn btn-secondary"
                    onClick={handleSave}
                    disabled={!hasUnsavedChanges || isSaving || isLoadingTopic || isGenerating}
                    title={hasUnsavedChanges ? "Guardar los cambios como borrador" : "No hay cambios sin guardar"}
                  >
                    <Save size={15} />
                    {isSaving ? "Guardando..." : hasUnsavedChanges ? "Guardar cambios" : "Guardado"}
                  </button>

                  <button 
                    className="btn btn-secondary"
                    onClick={() => handleValidate()}
                    disabled={isValidating || isLoadingTopic}
                  >
                    <CheckCircle2 size={15} />
                    {isValidating ? "Auditando..." : "Auditar"}
                  </button>

                  <button 
                    className="btn btn-primary"
                    onClick={handleGenerate}
                    disabled={isGenerating || isLoadingTopic}
                  >
                    <Sparkles size={15} />
                    {isGenerating ? "Redactando..." : "Generar con Arnés"}
                  </button>
                </div>
              </div>

              {/* Barra Superior de Estadísticas de la Lección (Con Skeleton Shimmer si carga) */}
              <div className="lesson-stats-strip">
                {isLoadingTopic ? (
                  <div className="skeleton-pill-box">
                    <div className="skeleton skeleton-pill" style={{ width: 110 }}></div>
                    <div className="skeleton skeleton-pill" style={{ width: 130 }}></div>
                    <div className="skeleton skeleton-pill" style={{ width: 120 }}></div>
                    <div className="skeleton skeleton-pill" style={{ width: 100 }}></div>
                    <div className="skeleton skeleton-pill" style={{ width: 90 }}></div>
                  </div>
                ) : (
                  <>
                    <div className="stats-strip-left fade-in">
                      <div className="stats-item" title="Total de caracteres del guion">
                        <Hash size={14} style={{ color: 'var(--accent-gold)' }} />
                        <span>Caracteres: <strong>{lessonStats.chars.toLocaleString()}</strong></span>
                      </div>

                      <div className="stats-item" title="Total de palabras y tiempo oral estimado">
                        <Clock size={14} style={{ color: 'var(--color-info)' }} />
                        <span>Palabras: <strong>{lessonStats.words.toLocaleString()}</strong> (~{lessonStats.estimatedMinutes} min oral)</span>
                      </div>

                      <div className="stats-item" title="Encabezados H1 y H2 (Bloques temporales)">
                        <Layers size={14} style={{ color: '#a78bfa' }} />
                        <span>Títulos: <strong>{lessonStats.totalTitles}</strong> ({lessonStats.h1Count} H1, {lessonStats.h2Count} H2)</span>
                      </div>

                      <div className="stats-item" title="Subtítulos H3 de temas específicos">
                        <FileText size={14} style={{ color: '#38bdf8' }} />
                        <span>Subtítulos: <strong>{lessonStats.totalSubtitles}</strong> (H3)</span>
                      </div>

                      <div className="stats-item" title="Citas canónicas RAG y textuales detectadas">
                        <Quote size={14} style={{ color: 'var(--color-success)' }} />
                        <span>Citas: <strong>{lessonStats.totalCitations}</strong> ({lessonStats.canonicalCitations.length} RAG)</span>
                      </div>
                    </div>

                    <div className="fade-in">
                      <span className={`stats-tag ${lessonStats.lengthClass}`}>
                        {lessonStats.lengthStatus}
                      </span>
                    </div>
                  </>
                )}
              </div>

              {/* Dynamic Split / Full View con Skeletons durante la carga */}
              <div className={`split-view mode-${viewMode}`}>
                {/* Editor Markdown */}
                <div className="editor-pane">
                  <div className="pane-header">
                    <span>Editor Markdown (H1/H2/H3)</span>
                    <span>{isLoadingTopic ? "Sincronizando..." : `${lessonStats.chars} caracteres (${markdownContent.split('\n').length} líneas)`}</span>
                  </div>
                  
                  {isLoadingTopic ? (
                    <div className="editor-skeleton-container">
                      <div className="skeleton skeleton-line" style={{ width: '40%', height: 22 }}></div>
                      <div className="skeleton skeleton-line" style={{ width: '90%' }}></div>
                      <div className="skeleton skeleton-line medium"></div>
                      <div className="skeleton skeleton-line short"></div>
                      <div style={{ height: 12 }}></div>
                      <div className="skeleton skeleton-line" style={{ width: '50%', height: 20 }}></div>
                      <div className="skeleton skeleton-line"></div>
                      <div className="skeleton skeleton-line medium"></div>
                      <div className="skeleton skeleton-line short"></div>
                    </div>
                  ) : (
                    <textarea 
                      className="markdown-textarea fade-in"
                      value={markdownContent}
                      onChange={(e) => setMarkdownContent(e.target.value)}
                      placeholder="Escriba o genere la lección magistral aquí..."
                    />
                  )}
                </div>

                {/* Live Preview (Centered & Optimized for Reading) */}
                <div className="preview-pane">
                  <div className="pane-header">
                    <span>Vista Previa Magistral (90 Minutos)</span>
                    <span style={{ color: 'var(--accent-gold)' }}>
                      {viewMode === 'preview' ? "Modo Lectura Inmersivo" : "Vista Previa"}
                    </span>
                  </div>
                  <div className="preview-wrapper">
                    {isLoadingTopic ? (
                      <div className="preview-skeleton-container">
                        <div className="skeleton skeleton-h1"></div>
                        <div className="skeleton skeleton-h2"></div>
                        <div className="skeleton skeleton-line"></div>
                        <div className="skeleton skeleton-line medium"></div>
                        <div className="skeleton skeleton-line short"></div>
                        <div className="skeleton skeleton-h2" style={{ width: '55%' }}></div>
                        <div className="skeleton skeleton-line"></div>
                        <div className="skeleton skeleton-line medium"></div>
                        <div className="skeleton skeleton-line short"></div>
                      </div>
                    ) : (
                      <div 
                        className="preview-content fade-in"
                        dangerouslySetInnerHTML={{ __html: marked.parse(markdownContent) }}
                      />
                    )}
                  </div>
                </div>
              </div>

              {/* Bottom Harness Panel colapsable */}
              <div className={`harness-panel ${isHarnessCollapsed ? 'collapsed' : ''}`}>
                <div className="harness-tabs">
                  <div className="harness-tabs-left">
                    <div 
                      className={`harness-tab ${harnessTab === 'stats' ? 'active' : ''}`}
                      onClick={() => { setHarnessTab('stats'); setIsHarnessCollapsed(false); }}
                    >
                      <BarChart3 size={14} style={{ marginRight: 6 }} /> Estadísticas de Lección
                    </div>
                    <div 
                      className={`harness-tab ${harnessTab === 'linter' ? 'active' : ''}`}
                      onClick={() => { setHarnessTab('linter'); setIsHarnessCollapsed(false); }}
                    >
                      🛡️ Linter de Formato {auditResult.format_valid ? <span className="audit-badge badge-pass" style={{ marginLeft: 6 }}>PASS</span> : <span className="audit-badge badge-fail" style={{ marginLeft: 6 }}>FAIL ({auditResult.format_violations?.length || 0})</span>}
                    </div>
                    <div 
                      className={`harness-tab ${harnessTab === 'factcheck' ? 'active' : ''}`}
                      onClick={() => { setHarnessTab('factcheck'); setIsHarnessCollapsed(false); }}
                    >
                      🔍 Auditoría de Citas RAG {auditResult.fact_valid ? <span className="audit-badge badge-pass" style={{ marginLeft: 6 }}>PASS</span> : <span className="audit-badge badge-fail" style={{ marginLeft: 6 }}>{auditResult.citation_results?.length || 0} CITAS</span>}
                    </div>
                    <div 
                      className={`harness-tab ${harnessTab === 'logs' ? 'active' : ''}`}
                      onClick={() => { setHarnessTab('logs'); setIsHarnessCollapsed(false); }}
                    >
                      📟 Trazas del Arnés ({logs.length})
                    </div>
                  </div>

                  {/* Toggle Minimizar/Expandir Consola */}
                  <button 
                    className="btn-icon" 
                    onClick={() => setIsHarnessCollapsed(!isHarnessCollapsed)}
                    title={isHarnessCollapsed ? "Expandir panel del arnés" : "Minimizar panel del arnés"}
                  >
                    {isHarnessCollapsed ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                  </button>
                </div>

                <div className="harness-content">
                  {harnessTab === 'stats' && (
                    <div>
                      {isLoadingTopic ? (
                        <div className="stats-grid">
                          <div className="skeleton" style={{ height: 75 }}></div>
                          <div className="skeleton" style={{ height: 75 }}></div>
                          <div className="skeleton" style={{ height: 75 }}></div>
                          <div className="skeleton" style={{ height: 75 }}></div>
                          <div className="skeleton" style={{ height: 75 }}></div>
                        </div>
                      ) : (
                        <div className="fade-in">
                          {/* Grilla de Cajas de Métricas */}
                          <div className="stats-grid">
                            <div className="stat-box">
                              <span className="stat-box-label">Longitud de Caracteres</span>
                              <span className="stat-box-value" style={{ color: 'var(--accent-gold-light)' }}>
                                {lessonStats.chars.toLocaleString()}
                              </span>
                              <span className="stat-box-desc">Rango objetivo: 35.000 a 42.000 caracteres</span>
                            </div>

                            <div className="stat-box">
                              <span className="stat-box-label">Volumen de Palabras</span>
                              <span className="stat-box-value" style={{ color: 'var(--color-info)' }}>
                                {lessonStats.words.toLocaleString()}
                              </span>
                              <span className="stat-box-desc">Estimado de clase oral: ~{lessonStats.estimatedMinutes} minutos</span>
                            </div>

                            <div className="stat-box">
                              <span className="stat-box-label">Estructura de Títulos</span>
                              <span className="stat-box-value" style={{ color: '#a78bfa' }}>
                                {lessonStats.totalTitles} Títulos
                              </span>
                              <span className="stat-box-desc">{lessonStats.h1Count} Título H1 + {lessonStats.h2Count} Bloques H2</span>
                            </div>

                            <div className="stat-box">
                              <span className="stat-box-label">Subtítulos Temáticos</span>
                              <span className="stat-box-value" style={{ color: '#38bdf8' }}>
                                {lessonStats.totalSubtitles} Subtítulos
                              </span>
                              <span className="stat-box-desc">Nivel H3 (profundización conceptual)</span>
                            </div>

                            <div className="stat-box">
                              <span className="stat-box-label">Citas y Referencias</span>
                              <span className="stat-box-value" style={{ color: 'var(--color-success)' }}>
                                {lessonStats.totalCitations} Citas
                              </span>
                              <span className="stat-box-desc">{lessonStats.canonicalCitations.length} Firmas RAG + {lessonStats.quotes.length} Textuales</span>
                            </div>
                          </div>

                          {/* Lista de citas detectadas */}
                          {lessonStats.canonicalCitations.length > 0 && (
                            <div style={{ marginTop: 8, fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                              <span style={{ color: 'var(--accent-gold)', fontWeight: 600 }}>Firmas RAG detectadas: </span>
                              {lessonStats.canonicalCitations.map((sig, i) => (
                                <span key={i} style={{ background: 'rgba(212, 175, 55, 0.1)', color: 'var(--accent-gold-light)', padding: '2px 6px', borderRadius: 4, marginRight: 6, display: 'inline-block', marginTop: 4 }}>
                                  {sig}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}

                  {harnessTab === 'linter' && (
                    <div>
                      <pre style={{ whiteSpace: 'pre-wrap', color: auditResult.format_valid ? 'var(--color-success)' : 'var(--color-danger)' }}>
                        {auditResult.format_summary || "El linter audita la jerarquía de encabezados (# ## ###) y prohíbe diagramas ASCII en bloques de código."}
                      </pre>
                    </div>
                  )}

                  {harnessTab === 'factcheck' && (
                    <div>
                      <pre style={{ whiteSpace: 'pre-wrap', color: auditResult.fact_valid ? 'var(--color-success)' : 'var(--color-warning)' }}>
                        {auditResult.fact_summary || "El Fact-Checker contrasta cada cita y mención de autores contra los fragmentos vectorizados de /knowledge_base/."}
                      </pre>
                    </div>
                  )}

                  {harnessTab === 'logs' && (
                    <div>
                      {logs.map((log, i) => (
                        <div key={i} style={{ color: log.includes('❌') ? 'var(--color-danger)' : log.includes('✅') ? 'var(--color-success)' : 'var(--text-secondary)' }}>
                          {log}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </>
          )}

          {activeTab === 'catalog' && (
            <div className="catalog-view">
              <div className="catalog-container">
                {/* Cabecera del Catálogo */}
                <div className="catalog-header">
                  <div className="catalog-header-title">
                    <h2>📚 Repositorio Documental RAG</h2>
                    <p>Corpus canónico de libros, ensayos y transcripciones vectorizadas en ChromaDB</p>
                  </div>
                  <div className="catalog-stats-pills">
                    <div className="catalog-stat-pill">
                      <span className="catalog-stat-value">4.042</span>
                      <span className="catalog-stat-label">Chunks RAG</span>
                    </div>
                    <div className="catalog-stat-pill">
                      <span className="catalog-stat-value">13</span>
                      <span className="catalog-stat-label">Libros PDF</span>
                    </div>
                    <div className="catalog-stat-pill">
                      <span className="catalog-stat-value">6</span>
                      <span className="catalog-stat-label">Videos</span>
                    </div>
                    <button 
                      className="btn btn-secondary"
                      onClick={handleIngest}
                      disabled={isIngesting}
                      style={{ alignSelf: 'center', marginLeft: 8 }}
                      title="Re-ejecutar ingestión y actualización del índice"
                    >
                      <RefreshCw size={14} className={isIngesting ? "spin" : ""} />
                      {isIngesting ? "Indexando..." : "Actualizar"}
                    </button>
                  </div>
                </div>

                {/* Tablas Estilizadas del Catálogo con Scroll Horizontal y Anchos de Columna */}
                <div 
                  className="catalog-content"
                  dangerouslySetInnerHTML={{ __html: marked.parse(sourcesCatalog) }}
                />
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
