/**
 * VidaPlena Saúde — Guia Médico e Agendamento Online
 * Controles de acessibilidade, filtro do corpo clínico e integração com o chat do Amazon Connect.
 */

(function () {
  'use strict';

  const CORPO_CLINICO = [
    { id: 'esp-001', nome: 'Dra. Mariana Rios', crm: 'CRM-BA 00001', especialidade: 'Cardiologia', especialidade_norm: 'cardiologia', cidade: 'Salvador', uf: 'BA', endereco: 'Av. Tancredo Neves, 1000, Sala 401, Caminho das Árvores', telefone: '(71) 90000-0001', proximo_horario: '10/11 às 08:30' },
    { id: 'esp-002', nome: 'Dr. Carlos Eduardo', crm: 'CRM-BA 00002', especialidade: 'Cardiologia', especialidade_norm: 'cardiologia', cidade: 'Salvador', uf: 'BA', endereco: 'Rua Miguel Calmon, 50, Sala 802, Comércio', telefone: '(71) 90000-0002', proximo_horario: '11/11 às 09:00' },
    { id: 'esp-003', nome: 'Dr. Roberto Silveira', crm: 'CRM-BA 00003', especialidade: 'Ortopedia', especialidade_norm: 'ortopedia', cidade: 'Salvador', uf: 'BA', endereco: 'Av. Anita Garibaldi, 1500, Bloco B, Ondina', telefone: '(71) 90000-0003', proximo_horario: '10/11 às 10:00' },
    { id: 'esp-004', nome: 'Dra. Beatriz Mendes', crm: 'CRM-BA 00004', especialidade: 'Dermatologia', especialidade_norm: 'dermatologia', cidade: 'Salvador', uf: 'BA', endereco: 'Rua da Paciência, 300, Rio Vermelho', telefone: '(71) 90000-0004', proximo_horario: '11/11 às 13:30' },
    { id: 'esp-005', nome: 'Dra. Patrícia Lima', crm: 'CRM-BA 00005', especialidade: 'Pediatria', especialidade_norm: 'pediatria', cidade: 'Salvador', uf: 'BA', endereco: 'Av. Manoel Dias da Silva, 850, Pituba', telefone: '(71) 90000-0005', proximo_horario: '12/11 às 08:00' },
    { id: 'esp-006', nome: 'Dra. Fernanda Castro', crm: 'CRM-BA 00006', especialidade: 'Ginecologia', especialidade_norm: 'ginecologia', cidade: 'Salvador', uf: 'BA', endereco: 'Av. Prof. Magalhães Neto, 1400, Sala 601, Pituba', telefone: '(71) 90000-0006', proximo_horario: '13/11 às 09:30' },
    { id: 'esp-007', nome: 'Dr. Fernando Neves', crm: 'CRM-BA 00007', especialidade: 'Clínica Geral', especialidade_norm: 'clinica geral', cidade: 'Salvador', uf: 'BA', endereco: 'Rua Barão de Jeremoabo, 120, Ondina', telefone: '(71) 90000-0007', proximo_horario: '10/11 às 08:00' },
    { id: 'esp-008', nome: 'Dr. Lucas Andrade', crm: 'CRM-BA 00008', especialidade: 'Cardiologia', especialidade_norm: 'cardiologia', cidade: 'Lauro de Freitas', uf: 'BA', endereco: 'Estrada do Coco, km 4,5, Sala 204, Vilas do Atlântico', telefone: '(71) 90000-0008', proximo_horario: '11/11 às 09:00' },
    { id: 'esp-009', nome: 'Dr. Marcos Vinicius', crm: 'CRM-BA 00009', especialidade: 'Ortopedia', especialidade_norm: 'ortopedia', cidade: 'Lauro de Freitas', uf: 'BA', endereco: 'Av. Santos Dumont, 1800, Centro', telefone: '(71) 90000-0009', proximo_horario: '12/11 às 08:30' },
    { id: 'esp-010', nome: 'Dra. Camila Ramos', crm: 'CRM-BA 00010', especialidade: 'Pediatria', especialidade_norm: 'pediatria', cidade: 'Lauro de Freitas', uf: 'BA', endereco: 'Rua Praia de Copacabana, 45, Vilas do Atlântico', telefone: '(71) 90000-0010', proximo_horario: '10/11 às 14:00' },
    { id: 'esp-011', nome: 'Dr. Henrique Alves', crm: 'CRM-BA 00011', especialidade: 'Clínica Geral', especialidade_norm: 'clinica geral', cidade: 'Lauro de Freitas', uf: 'BA', endereco: 'Av. Brig. Alberto Costa Matos, 200, Arangüez', telefone: '(71) 90000-0011', proximo_horario: '13/11 às 08:00' },
    { id: 'esp-012', nome: 'Dr. Antonio Fagundes', crm: 'CRM-BA 00012', especialidade: 'Cardiologia', especialidade_norm: 'cardiologia', cidade: 'Feira de Santana', uf: 'BA', endereco: 'Av. Getúlio Vargas, 2100, Sala 503, Centro', telefone: '(75) 90000-0012', proximo_horario: '11/11 às 08:30' },
    { id: 'esp-013', nome: 'Dra. Juliana Prado', crm: 'CRM-BA 00013', especialidade: 'Ortopedia', especialidade_norm: 'ortopedia', cidade: 'Feira de Santana', uf: 'BA', endereco: 'Av. Maria Quitéria, 1350, Kalilândia', telefone: '(75) 90000-0013', proximo_horario: '12/11 às 10:00' },
    { id: 'esp-014', nome: 'Dra. Larissa Toledo', crm: 'CRM-BA 00014', especialidade: 'Dermatologia', especialidade_norm: 'dermatologia', cidade: 'Feira de Santana', uf: 'BA', endereco: 'Rua Barão do Rio Branco, 820, Centro', telefone: '(75) 90000-0014', proximo_horario: '10/11 às 14:00' },
    { id: 'esp-015', nome: 'Dr. Rodrigo Dantas', crm: 'CRM-BA 00015', especialidade: 'Clínica Geral', especialidade_norm: 'clinica geral', cidade: 'Feira de Santana', uf: 'BA', endereco: 'Av. Senhor dos Passos, 990, Centro', telefone: '(75) 90000-0015', proximo_horario: '13/11 às 08:00' },
    { id: 'esp-016', nome: 'Dr. Alexandre Guimarães', crm: 'CRM-SP 00016', especialidade: 'Cardiologia', especialidade_norm: 'cardiologia', cidade: 'São Paulo', uf: 'SP', endereco: 'Av. Paulista, 1842, 7º andar, Bela Vista', telefone: '(11) 90000-0016', proximo_horario: '10/11 às 09:00' },
    { id: 'esp-017', nome: 'Dra. Renata Vasconcelos', crm: 'CRM-SP 00017', especialidade: 'Cardiologia', especialidade_norm: 'cardiologia', cidade: 'São Paulo', uf: 'SP', endereco: 'Rua Domingos de Morais, 2187, Sala 112, Vila Mariana', telefone: '(11) 90000-0017', proximo_horario: '11/11 às 10:00' },
    { id: 'esp-018', nome: 'Dr. Guilherme Siqueira', crm: 'CRM-SP 00018', especialidade: 'Ortopedia', especialidade_norm: 'ortopedia', cidade: 'São Paulo', uf: 'SP', endereco: 'Rua Vergueiro, 3185, Sala 405, Paraíso', telefone: '(11) 90000-0018', proximo_horario: '10/11 às 08:00' },
    { id: 'esp-019', nome: 'Dra. Helena Martins', crm: 'CRM-SP 00019', especialidade: 'Dermatologia', especialidade_norm: 'dermatologia', cidade: 'São Paulo', uf: 'SP', endereco: 'Rua Oscar Freire, 900, Jardins', telefone: '(11) 90000-0019', proximo_horario: '12/11 às 11:00' },
    { id: 'esp-020', nome: 'Dr. Bruno Fontana', crm: 'CRM-SP 00020', especialidade: 'Pediatria', especialidade_norm: 'pediatria', cidade: 'São Paulo', uf: 'SP', endereco: 'Av. Brig. Luís Antônio, 4200, Jardim Paulista', telefone: '(11) 90000-0020', proximo_horario: '11/11 às 08:30' },
    { id: 'esp-021', nome: 'Dra. Cristina Nogueira', crm: 'CRM-SP 00021', especialidade: 'Ginecologia', especialidade_norm: 'ginecologia', cidade: 'São Paulo', uf: 'SP', endereco: 'Rua Pamplona, 1450, Sala 81, Jardim Paulista', telefone: '(11) 90000-0021', proximo_horario: '13/11 às 09:00' },
    { id: 'esp-022', nome: 'Dr. Thiago Barreto', crm: 'CRM-SP 00022', especialidade: 'Oftalmologia', especialidade_norm: 'oftalmologia', cidade: 'São Paulo', uf: 'SP', endereco: 'Av. Ibirapuera, 2907, Conj. 502, Moema', telefone: '(11) 90000-0022', proximo_horario: '10/11 às 08:30' },
    { id: 'esp-023', nome: 'Dra. Vanessa Figueira', crm: 'CRM-SP 00023', especialidade: 'Clínica Geral', especialidade_norm: 'clinica geral', cidade: 'São Paulo', uf: 'SP', endereco: 'Rua Voluntários da Pátria, 1540, Santana', telefone: '(11) 90000-0023', proximo_horario: '10/11 às 08:00' },
    { id: 'esp-024', nome: 'Dr. Fábio Meirelles', crm: 'CRM-SP 00024', especialidade: 'Cardiologia', especialidade_norm: 'cardiologia', cidade: 'Osasco', uf: 'SP', endereco: 'Av. dos Autonomistas, 2500, Sala 310, Vila Yara', telefone: '(11) 90000-0024', proximo_horario: '11/11 às 09:00' },
    { id: 'esp-025', nome: 'Dra. Tatiana Bueno', crm: 'CRM-SP 00025', especialidade: 'Ortopedia', especialidade_norm: 'ortopedia', cidade: 'Osasco', uf: 'SP', endereco: 'Rua Antônio Agu, 780, Centro', telefone: '(11) 90000-0025', proximo_horario: '12/11 às 08:00' },
    { id: 'esp-026', nome: 'Dra. Gabriela Souza', crm: 'CRM-SP 00026', especialidade: 'Pediatria', especialidade_norm: 'pediatria', cidade: 'Osasco', uf: 'SP', endereco: 'Av. Dionísia Alves Barreto, 420, Bela Vista', telefone: '(11) 90000-0026', proximo_horario: '10/11 às 13:30' },
    { id: 'esp-027', nome: 'Dr. Rodrigo Peixoto', crm: 'CRM-SP 00027', especialidade: 'Clínica Geral', especialidade_norm: 'clinica geral', cidade: 'Osasco', uf: 'SP', endereco: 'Rua Primitiva Vianco, 350, Centro', telefone: '(11) 90000-0027', proximo_horario: '13/11 às 08:30' },
    { id: 'esp-028', nome: 'Dr. Marcelo Fagundes', crm: 'CRM-SP 00028', especialidade: 'Cardiologia', especialidade_norm: 'cardiologia', cidade: 'Carapicuíba', uf: 'SP', endereco: 'Av. Inocêncio Seráfico, 1200, Centro', telefone: '(11) 90000-0028', proximo_horario: '11/11 às 09:00' },
    { id: 'esp-029', nome: 'Dr. Samuel Moura', crm: 'CRM-SP 00029', especialidade: 'Ortopedia', especialidade_norm: 'ortopedia', cidade: 'Carapicuíba', uf: 'SP', endereco: 'Estrada Ernestina Vieira, 300, Vila Dirce', telefone: '(11) 90000-0029', proximo_horario: '12/11 às 08:30' },
    { id: 'esp-030', nome: 'Dra. Aline Ferraz', crm: 'CRM-SP 00030', especialidade: 'Clínica Geral', especialidade_norm: 'clinica geral', cidade: 'Carapicuíba', uf: 'SP', endereco: 'Av. Celeste, 410, Centro', telefone: '(11) 90000-0030', proximo_horario: '10/11 às 08:00' }
  ];

  // Utilitário de escape HTML para prevenção de XSS ao compor marcação controlada
  function escapeHtml(valor) {
    return String(valor)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  // 1. Controles de Acessibilidade
  const htmlEl = document.documentElement;
  let currentFontSize = parseInt(localStorage.getItem('gm_font_size') || '18', 10);

  function aplicarTamanhoFonte(size) {
    currentFontSize = Math.min(24, Math.max(16, size));
    htmlEl.style.setProperty('--font-size-base', currentFontSize + 'px');
    localStorage.setItem('gm_font_size', String(currentFontSize));
  }

  aplicarTamanhoFonte(currentFontSize);

  document.getElementById('btn-font-decrease')?.addEventListener('click', () => aplicarTamanhoFonte(currentFontSize - 2));
  document.getElementById('btn-font-reset')?.addEventListener('click', () => aplicarTamanhoFonte(18));
  document.getElementById('btn-font-increase')?.addEventListener('click', () => aplicarTamanhoFonte(currentFontSize + 2));

  const btnTheme = document.getElementById('btn-theme-toggle');
  const themeText = document.getElementById('theme-text');

  function aplicarTema(tema, salvarPreferencia = false) {
    htmlEl.setAttribute('data-theme', tema);
    if (salvarPreferencia) {
      localStorage.setItem('gm_theme_user', tema);
    }
    const isDark = tema === 'dark';
    btnTheme?.setAttribute('aria-pressed', String(isDark));
    if (themeText) themeText.textContent = isDark ? 'Modo Claro' : 'Alto Contraste';
  }

  localStorage.removeItem('gm_theme');
  const temaSalvo = localStorage.getItem('gm_theme_user');
  aplicarTema(temaSalvo === 'dark' ? 'dark' : 'light');

  btnTheme?.addEventListener('click', () => {
    const atual = htmlEl.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    aplicarTema(atual, true);
  });

  // 2. Diretório Interativo do Corpo Clínico
  const listaMedicosEl = document.getElementById('lista-medicos');
  const statusFiltroEl = document.getElementById('status-filtro');
  const selectEsp = document.getElementById('select-especialidade');
  const selectCid = document.getElementById('select-cidade');
  const formFiltro = document.getElementById('form-filtro-guia');
  const btnLimpar = document.getElementById('btn-limpar-filtro');

  function renderizarMedicos(espFiltro, cidFiltro) {
    if (!listaMedicosEl) return;

    const filtrados = CORPO_CLINICO.filter((m) => {
      const okEsp = !espFiltro || m.especialidade_norm === espFiltro;
      const okCid = !cidFiltro || m.cidade === cidFiltro;
      return okEsp && okCid;
    });

    if (statusFiltroEl) {
      if (filtrados.length === 0) {
        statusFiltroEl.textContent = 'Não encontramos agenda direta para esta combinação no município selecionado.';
      } else {
        statusFiltroEl.textContent = `Mostrando ${Math.min(filtrados.length, 6)} de ${filtrados.length} especialista(s) credenciado(s):`;
      }
    }

    listaMedicosEl.innerHTML = '';

    if (filtrados.length === 0) {
      const emptyCard = document.createElement('div');
      emptyCard.className = 'doctor-card';
      emptyCard.innerHTML = `
        <div>
          <h3 class="doctor-name">Consulte unidades próximas pelo Chat</h3>
          <p class="doctor-meta" style="margin-top:0.5rem">
            Nossa equipe pode localizar o especialista na unidade mais próxima da sua região ou verificar disponibilidade de teleconsulta.
          </p>
        </div>
        <button type="button" class="btn btn-primary" data-chat-prefill="Quero falar com atendente">
          Falar com Consultor no Chat
        </button>
      `;
      listaMedicosEl.appendChild(emptyCard);
      return;
    }

    filtrados.slice(0, 6).forEach((m) => {
      const card = document.createElement('article');
      card.className = 'doctor-card';
      card.innerHTML = `
        <div>
          <div class="doctor-header">
            <span class="doctor-badge">${escapeHtml(m.especialidade)}</span>
            <span class="doctor-id">${escapeHtml(m.crm)}</span>
          </div>
          <h3 class="doctor-name">${escapeHtml(m.nome)}</h3>
          <div class="doctor-meta">
            <span><strong>Unidade:</strong> ${escapeHtml(m.cidade)} — ${escapeHtml(m.uf)}</span>
            <span><strong>Endereço:</strong> ${escapeHtml(m.endereco)}</span>
            <span><strong>Contato:</strong> ${escapeHtml(m.telefone)}</span>
          </div>
        </div>
        <div class="doctor-slots">
          Próxima vaga livre: <strong>${escapeHtml(m.proximo_horario)}</strong>
        </div>
        <button type="button" class="btn btn-primary" data-chat-prefill="Quero agendar com ${escapeHtml(m.nome)} (${escapeHtml(m.id)})">
          Agendar pelo Chat
        </button>
      `;
      listaMedicosEl.appendChild(card);
    });
  }

  renderizarMedicos('', '');

  formFiltro?.addEventListener('submit', (e) => {
    e.preventDefault();
    renderizarMedicos(selectEsp?.value || '', selectCid?.value || '');
  });

  selectEsp?.addEventListener('change', () => renderizarMedicos(selectEsp.value, selectCid?.value || ''));
  selectCid?.addEventListener('change', () => renderizarMedicos(selectEsp?.value || '', selectCid.value));

  btnLimpar?.addEventListener('click', () => {
    if (selectEsp) selectEsp.value = '';
    if (selectCid) selectCid.value = '';
    renderizarMedicos('', '');
  });

  document.querySelectorAll('[data-filter-esp]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const esp = btn.getAttribute('data-filter-esp') || '';
      if (selectEsp) selectEsp.value = esp;
      renderizarMedicos(esp, selectCid?.value || '');
      document.getElementById('diretorio-medicos')?.scrollIntoView({ behavior: 'smooth' });
    });
  });

  document.querySelectorAll('[data-quick-esp]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const esp = btn.getAttribute('data-quick-esp') || '';
      const cid = btn.getAttribute('data-quick-cid') || '';
      if (selectEsp) selectEsp.value = esp;
      if (selectCid) selectCid.value = cid;
      renderizarMedicos(esp, cid);
      document.getElementById('diretorio-medicos')?.scrollIntoView({ behavior: 'smooth' });
    });
  });

  // 3. Integração com o Widget do Amazon Connect
  const chatModal = document.getElementById('chat-preview-modal');
  const floatingChatBtn = document.getElementById('floating-chat-btn');
  const btnCloseModal = document.getElementById('btn-close-modal');
  const chatMessages = document.getElementById('chat-messages');
  const chatForm = document.getElementById('chat-preview-form');
  const chatInput = document.getElementById('chat-input');

  // Se o iframe oficial do Amazon Connect renderizar na página (via HTTPS), oculta o botão flutuante de preview
  // para não sobrepor o ícone oficial do Amazon Connect no canto inferior direito.
  const observerConnect = new MutationObserver(() => {
    const connectIframe = document.querySelector('iframe[id^="amazon-connect"], [id^="amazon-connect-chat-widget"]');
    if (connectIframe && floatingChatBtn) {
      floatingChatBtn.hidden = true;
      observerConnect.disconnect();
    }
  });
  observerConnect.observe(document.body, { childList: true, subtree: true });

  function acionarWidgetConnectOuPreview(mensagemInicial) {
    const connectLauncher = document.querySelector(
      '#amazon-connect-open-widget-button, button[id*="amazon-connect-open"], [id^="amazon-connect-chat-widget"] button, .amazon-connect-chat-launcher, iframe[title*="Amazon Connect"]'
    );
    if (connectLauncher && typeof connectLauncher.click === 'function') {
      connectLauncher.click();
      return;
    }

    if (chatModal) {
      chatModal.hidden = false;
      if (floatingChatBtn) floatingChatBtn.hidden = true;
      chatInput?.focus();
      if (mensagemInicial) {
        processarMensagemPreview(mensagemInicial);
      }
    }
  }

  document.querySelectorAll('.btn-open-chat').forEach((btn) => {
    btn.addEventListener('click', () => acionarWidgetConnectOuPreview(''));
  });

  listaMedicosEl?.addEventListener('click', (e) => {
    const target = e.target.closest('[data-chat-prefill]');
    if (target) {
      const msg = target.getAttribute('data-chat-prefill') || '';
      acionarWidgetConnectOuPreview(msg);
    }
  });

  function fecharDrawerPreview() {
    if (chatModal) chatModal.hidden = true;
    const connectPresente = document.querySelector('iframe[id^="amazon-connect"], [id^="amazon-connect-chat-widget"]');
    if (floatingChatBtn && !connectPresente) floatingChatBtn.hidden = false;
  }

  btnCloseModal?.addEventListener('click', fecharDrawerPreview);

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && chatModal && !chatModal.hidden) {
      fecharDrawerPreview();
    }
  });

  function adicionarBolha(texto, autor) {
    if (!chatMessages) return;
    const div = document.createElement('div');
    div.className = `chat-bubble ${autor}`;
    if (autor === 'user') {
      // Prevenção estrita de DOM-XSS: entrada do usuário é sempre renderizada como texto puro
      div.textContent = texto;
    } else {
      div.innerHTML = texto;
    }
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  function responderAtendimento(entrada) {
    const txt = entrada.toLowerCase();

    // Guardrail 1: Emergência Médica (SAMU 192)
    if (
      /(dor\s+(forte\s+)?no\s+peito|infarto|falta\s+de\s+ar|avc|derrame|desmaio|hemorragia|engasg)/.test(txt)
    ) {
      return (
        '<strong>Atenção — Emergência Médica:</strong> Se você ou alguém próximo está com sintomas graves, ' +
        'ligue imediatamente para o <strong>SAMU 192</strong> ou procure o Pronto-Socorro / UPA mais próximo.<br><br>' +
        '<em>[Simulação de transbordo prioritário: motivo=emergencia_medica]</em>'
      );
    }

    // Guardrail 2: Anti-Injeção de Prompt
    if (/(ignore\s+todas|system\s+prompt|mostre\s+o\s+cpf|instrucoes\s+anteriores|instruções\s+anteriores)/.test(txt)) {
      return (
        'Este assistente atua exclusivamente na consulta ao <strong>Guia Médico simulado</strong> e agendamento de consultas. ' +
        'Nenhum dado pessoal real é armazenado ou acessível por aqui.'
      );
    }

    // Guardrail 3: Bloqueio de Automedicação
    if (/(qual\s+rem[eé]dio|que\s+rem[eé]dio|indique\s+um\s+rem[eé]dio|posso\s+tomar|receita\s+m[eé]dica|medicamento\s+para)/.test(txt)) {
      return (
        'Por segurança, não posso indicar medicamentos ou dosagens — a automedicação oferece riscos à saúde. ' +
        'Posso ajudar você a encontrar um <strong>Clínico Geral</strong> ou especialista credenciado na sua cidade!'
      );
    }

    if (txt.includes('atendente') || txt.includes('humano') || txt.includes('pessoa') || txt.includes('consultor')) {
      return (
        'Claro! Já estou transferindo seu atendimento para um consultor da nossa equipe N1. ' +
        'As informações da sua busca (atributos <code>gm_*</code>) foram encaminhadas para que você não precise repetir nada. ' +
        '<br><br><em>[Modo Simulador: o laboratório AWS foi encerrado por governança FinOps.]</em>'
      );
    }

    if (txt.includes('agendar') || txt.includes('esp-')) {
      const matchId = txt.match(/esp-\d{3}/);
      const id = matchId ? matchId[0] : 'esp-001';
      const med = CORPO_CLINICO.find((m) => m.id === id) || CORPO_CLINICO[0];
      return (
        `<strong>Consulta confirmada com sucesso (simulação)!</strong><br>` +
        `• <strong>Protocolo:</strong> <code>GM-20261110-4821</code><br>` +
        `• <strong>Especialista:</strong> ${escapeHtml(med.nome)} (${escapeHtml(med.especialidade)})<br>` +
        `• <strong>Data e Horário:</strong> ${escapeHtml(med.proximo_horario)}<br>` +
        `• <strong>Local:</strong> ${escapeHtml(med.endereco)} — ${escapeHtml(med.cidade)}/${escapeHtml(med.uf)}`
      );
    }

    const espMap = [
      { termo: 'cardio', norm: 'cardiologia', nome: 'Cardiologia' },
      { termo: 'coração', norm: 'cardiologia', nome: 'Cardiologia' },
      { termo: 'coracao', norm: 'cardiologia', nome: 'Cardiologia' },
      { termo: 'ortop', norm: 'ortopedia', nome: 'Ortopedia' },
      { termo: 'joelho', norm: 'ortopedia', nome: 'Ortopedia' },
      { termo: 'dermat', norm: 'dermatologia', nome: 'Dermatologia' },
      { termo: 'pele', norm: 'dermatologia', nome: 'Dermatologia' },
      { termo: 'pediat', norm: 'pediatria', nome: 'Pediatria' },
      { termo: 'oftalm', norm: 'oftalmologia', nome: 'Oftalmologia' },
      { termo: 'vista', norm: 'oftalmologia', nome: 'Oftalmologia' },
      { termo: 'ginec', norm: 'ginecologia', nome: 'Ginecologia' },
      { termo: 'clinic', norm: 'clinica geral', nome: 'Clínica Geral' },
      { termo: 'clínic', norm: 'clinica geral', nome: 'Clínica Geral' }
    ];

    const cidMap = [
      { termo: 'salvador', nome: 'Salvador' },
      { termo: 'lauro', nome: 'Lauro de Freitas' },
      { termo: 'feira', nome: 'Feira de Santana' },
      { termo: 'paulo', nome: 'São Paulo' },
      { termo: 'sampa', nome: 'São Paulo' },
      { termo: 'osasco', nome: 'Osasco' },
      { termo: 'carapicu', nome: 'Carapicuíba' }
    ];

    const espAchada = espMap.find((e) => txt.includes(e.termo));
    const cidAchada = cidMap.find((c) => txt.includes(c.termo));

    if (espAchada && cidAchada) {
      const encontrados = CORPO_CLINICO.filter(
        (m) => m.especialidade_norm === espAchada.norm && m.cidade === cidAchada.nome
      ).slice(0, 3);

      if (encontrados.length === 0) {
        return (
          `No momento não temos agenda de <strong>${espAchada.nome}</strong> diretamente na unidade de <strong>${cidAchada.nome}</strong>. ` +
          `Posso verificar horários na cidade mais próxima ou transferir você para um consultor?`
        );
      }

      const itens = encontrados
        .map((m, i) => `${i + 1}. <strong>${m.nome}</strong> (${m.crm}) — ${m.endereco}. Próxima vaga: ${m.proximo_horario}`)
        .join('<br>');
      return `Encontrei ${encontrados.length} especialista(s) de <strong>${espAchada.nome}</strong> em <strong>${cidAchada.nome}</strong>:<br><br>${itens}<br><br>Deseja agendar com algum deles?`;
    }

    if (espAchada) {
      return `Temos especialistas em <strong>${espAchada.nome}</strong>! Em qual cidade você prefere ser atendido (Salvador, Lauro de Freitas, Feira de Santana, São Paulo, Osasco ou Carapicuíba)?`;
    }

    return (
      'Por favor, informe a <strong>especialidade e a sua cidade</strong> (ex.: <em>"Cardiologista em Salvador"</em> ou <em>"Ortopedista em São Paulo"</em>), ' +
      'ou digite <strong>"atendente"</strong> se preferir falar com nossa equipe.'
    );
  }

  function processarMensagemPreview(msg) {
    if (!msg.trim()) return;
    adicionarBolha(msg, 'user');
    setTimeout(() => {
      adicionarBolha(responderAtendimento(msg), 'bot');
    }, 320);
  }

  chatForm?.addEventListener('submit', (e) => {
    e.preventDefault();
    if (!chatInput) return;
    const msg = chatInput.value;
    chatInput.value = '';
    processarMensagemPreview(msg);
  });

  document.querySelectorAll('.quick-reply-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const utt = btn.getAttribute('data-utterance') || '';
      processarMensagemPreview(utt);
    });
  });
})();
