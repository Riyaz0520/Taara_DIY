/* TAARAA OS Unified Desktop Stakeholder Portal (Printer, Fabricator, Logistics, Installer, ProofRunner) */
(function (global) {
  const S = () => global.TaaraaStore;
  const UI = () => global.TaaraaUI;
  const G = () => global.TaaraaGen;
  const esc = (v) => S().escapeHtml(v);

  const makePlaceholderSVG = (label, sub, bg = '%23f8fafc', stroke = '%23cbd5e1') =>
    `data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450" viewBox="0 0 800 450"><rect width="800" height="450" fill="${bg}"/><rect x="25" y="25" width="750" height="400" rx="12" fill="%23ffffff" stroke="${stroke}" stroke-width="2"/><text x="400" y="210" font-family="system-ui,-apple-system,sans-serif" font-size="20" font-weight="bold" fill="%23334155" text-anchor="middle">${encodeURIComponent(label)}</text><text x="400" y="245" font-family="system-ui,-apple-system,sans-serif" font-size="14" fill="%2364748b" text-anchor="middle">${encodeURIComponent(sub)}</text></svg>`;

  const BILLBOARD_SVG = makePlaceholderSVG('Billboard Installation View', 'Daylight Commercial Sightline');
  const RAMRAJ_PROOF_SVG = makePlaceholderSVG('Verified Production Output', 'Brand Reference Proof');
  const STORE_LAUNCH_SVG = makePlaceholderSVG('Logistics / Custody Handover', 'Consignment Handover Verified');
  const ANNA_NAGAR_SVG = makePlaceholderSVG('Structural Framework & Assembly', 'MS Unipole Steel Materials');

  const ROLE_OPTIONS = [
    { key: 'printer', label: 'Printer', badge: 'PRINTER', icon: 'printer', prefix: 'PRN', defaultBusiness: 'Chennai Print Hub', defaultGst: '33AABCC1234A1Z5', defaultMobile: '+91 98765 54321', defaultEmail: 'print@chennaiprinthub.in', defaultAddress: '24 Mount Road, Chennai', defaultPincode: '600002', defaultNizam: 'NIZAM-PRN-CH-00198' },
    { key: 'fabricator', label: 'Fabricator', badge: 'FABRICATOR', icon: 'factory', prefix: 'FAB', defaultBusiness: 'Metro Signworks', defaultGst: '33AABCM1234F1Z5', defaultMobile: '+91 98765 43210', defaultEmail: 'contact@metrosignworks.in', defaultAddress: '12 Mount Road, Chennai', defaultPincode: '600002', defaultNizam: 'NIZAM-FAB-CH-00241' },
    { key: 'logistics', label: 'Logistics Partner', badge: 'LOGISTICS PARTNER', icon: 'truck', prefix: 'LOG', defaultBusiness: 'FastMove Logistics', defaultGst: '33AABCL1234A1Z6', defaultMobile: '+91 98989 89800', defaultEmail: 'ops@fastmovelogistics.in', defaultAddress: '88 GST Road, Guindy, Chennai', defaultPincode: '600032', defaultNizam: 'NIZAM-LOG-CH-00312' },
    { key: 'installer', label: 'Erector / Installer', badge: 'INSTALLER', icon: 'hard-hat', prefix: 'INS', defaultBusiness: 'Skyline Installers Crew', defaultGst: '33AABCI1234A1Z5', defaultMobile: '+91 98765 12345', defaultEmail: 'field@skylineinstallers.in', defaultAddress: '15 Usman Road, T. Nagar, Chennai', defaultPincode: '600017', defaultNizam: 'NIZAM-INS-CH-00455' },
  ];

  const ROLE_LABELS = {
    printer: {
      dualHeader: 'Dual Proof Verification: Completed Poster & Collected by Installer',
      s1Title: '1. Printer has completed the poster',
      s1Sub: 'Large-format digital printer has finished printing the brand poster with accurate colors, layout, and details',
      s1Badge: '1. PRINTER HAS COMPLETED THE POSTER',
      s1Empty: 'Space 1: No Completed Poster Photo Yet',
      s2Title: '2. Poster collected by the installer',
      s2Sub: 'Professional installer carefully collecting finished printed poster',
      s2Badge: '2. POSTER COLLECTED BY THE INSTALLER',
      s2Empty: 'Space 2: No Poster Collection Photo Yet',
      custody: '<strong>Assigned Installer:</strong> Suresh Kumar (Skyline Installers • TN-09-AK-4412)',
    },
    fabricator: {
      dualHeader: 'Dual Proof Verification: Ready Products & Collected by Logistics',
      s1Title: '1. Fabricator has created the ready products',
      s1Sub: 'Workshop showing completed fabricated product neatly arranged and ready for collection',
      s1Badge: '1. FABRICATOR HAS CREATED THE READY PRODUCTS',
      s1Empty: 'Space 1: No Ready Products Photo Yet',
      s2Title: '2. Logistic collecting the product from the fabricator',
      s2Sub: 'Logistics worker carefully collecting finished product from fabricator workshop',
      s2Badge: '2. LOGISTIC COLLECTING PRODUCT FROM FABRICATOR',
      s2Empty: 'Space 2: No Logistic Collection Photo Yet',
      custody: '<strong>Assigned Logistics:</strong> FastMove Freight Carrier (TN-07-BL-8821)',
    },
    logistics: {
      dualHeader: 'Dual Proof Verification: Delivering to Installer & Delivered on Site',
      s1Title: '1. Logistic delivering the product to the installer',
      s1Sub: 'Logistics worker handing over packaged product to installer at job site or commercial location',
      s1Badge: '1. LOGISTIC DELIVERING PRODUCT TO INSTALLER',
      s1Empty: 'Space 1: No Logistic Delivery Photo Yet',
      s2Title: '2. Product delivered safely on site',
      s2Sub: 'Packaged product delivered to installation location with brand design clearly visible',
      s2Badge: '2. PRODUCT DELIVERED SAFELY ON SITE',
      s2Empty: 'Space 2: No Delivered Site Photo Yet',
      custody: '<strong>Site Delivery Destination:</strong> Panagal Park Junction (CH17-02-001)',
    },
    installer: {
      dualHeader: 'Dual Proof Verification: Collected Products & Completed Installation',
      s1Title: '1. Installer collecting products from the fabricator',
      s1Sub: 'Installer receiving finished fabricated product from fabricator in workshop loading area',
      s1Badge: '1. INSTALLER COLLECTING PRODUCTS FROM FABRICATOR',
      s1Empty: 'Space 1: No Products Collection Photo Yet',
      s2Title: '2. Installer has completed the installation',
      s2Sub: 'Professional installer standing next to freshly installed poster/signage on clean modern wall or storefront',
      s2Badge: '2. INSTALLER HAS COMPLETED THE INSTALLATION',
      s2Empty: 'Space 2: No Installation Completed Photo Yet',
      custody: '<strong>On-Site Installation Crew:</strong> 40-Ton Mobile Crane Unit &amp; Skyline Riggers',
    },
    'proof-runner': {
      dualHeader: 'Dual Proof Verification: Scanner Interface & Proof Runner Scanning',
      s1Title: '1. Scanner interface displaying the design',
      s1Sub: 'Clean modern smartphone screen mockup showing a barcode/QR scanner interface with brand design preview',
      s1Badge: '1. SCANNER INTERFACE DISPLAYING THE DESIGN',
      s1Empty: 'Space 1: No Scanner Interface Image Yet',
      s2Title: '2. Proof runner scanning the product',
      s2Sub: 'Professional proof runner holding a smartphone scanning the barcode/QR code on the branded poster/product',
      s2Badge: '2. PROOF RUNNER SCANNING THE PRODUCT',
      s2Empty: 'Space 2: No Proof Runner Scanning Photo Yet',
      custody: '<strong>Audit Coordinates:</strong> GPS Lat 13.0418° N, Long 80.2341° E',
    },
  };

  function getRoleMeta(key) {
    return ROLE_OPTIONS.find((r) => r.key === key) || ROLE_OPTIONS[0];
  }

  function loadProfile(roleKey) {
    const meta = getRoleMeta(roleKey);
    try {
      const saved = localStorage.getItem(`taaraa-stakeholder-${roleKey}`);
      if (saved) return JSON.parse(saved);
    } catch { }
    return {
      businessName: meta.defaultBusiness,
      role: meta.key,
      roleLabel: meta.label,
      roleBadge: meta.badge,
      gst: meta.defaultGst,
      mobile: meta.defaultMobile,
      email: meta.defaultEmail,
      address: meta.defaultAddress,
      pincode: meta.defaultPincode,
      nizamId: meta.defaultNizam,
      avatar: '/assets/ravi_avatar.jpg',
      walletBalance: 45200,
    };
  }

  function getInitialCompletedJobs(role) {
    try {
      const stored = localStorage.getItem(`taaraa_completed_jobs_${role}`);
      if (stored) {
        const parsed = JSON.parse(stored);
        if (Array.isArray(parsed) && parsed.length > 0) return parsed;
      }
    } catch { }
    const rc = (role || 'prn').toUpperCase().slice(0, 3);
    return [
      {
        id: `CMP-${rc}-101`,
        type: 'agency',
        jobCode: `JOB-${rc}-2041`,
        assetCode: 'Ch17-001',
        campaignName: 'RAMRAJ Festive Campaign',
        brandName: 'RAMRAJ',
        location: 'Mount Road Junction, Chennai',
        completedAt: '25 Oct 2026',
        amount: '₹8,500',
        status: 'Completed',
        specs: role === 'printer' ? 'Flex print • 40 × 20 ft • UV finish' : role === 'fabricator' ? 'MS Frame Structure • 40 × 20 ft' : role === 'logistics' ? 'Heavy flatbed transport & site delivery' : role === 'installer' ? '40-Ton Mobile Crane Unit installation' : 'Daylight Billboard Sightline Audit',
        space1Proof: RAMRAJ_PROOF_SVG,
        space2Proof: STORE_LAUNCH_SVG,
        notes: 'Completed and verified by brand and agency.',
      },
      {
        id: `IND-${rc}-2087`,
        type: 'individual',
        jobCode: `IND-${rc}-2087`,
        campaignName: 'Anna Nagar Store Launch',
        brandName: 'Arun Kumar',
        customerName: 'Arun Kumar',
        location: '2nd Avenue, Anna Nagar, Chennai',
        completedAt: '28 Oct 2026',
        amount: '₹6,500',
        status: 'Completed',
        specs: 'Vinyl banner • 20 × 10 ft • Urgent 24h',
        space1Proof: RAMRAJ_PROOF_SVG,
        space2Proof: ANNA_NAGAR_SVG,
        notes: 'Customer signed off on site delivery.',
      },
    ];
  }

  function initStakeholderPortal() {
    const root = document.getElementById('stakeholder-portal-root');
    if (!root) return;

    const currentRoleKey = root.getAttribute('data-role') || 'printer';
    const initScreenAttr = root.getAttribute('data-initial-screen') || '';
    const roleMeta = getRoleMeta(currentRoleKey);
    const roleCopy = ROLE_LABELS[currentRoleKey] || ROLE_LABELS.printer;

    let profile = loadProfile(currentRoleKey);

    let activeScreen = ['dashboard', 'create-job', 'ongoing-job', 'completed-job', 'wallet', 'account', 'signup', 'signin'].includes(initScreenAttr)
      ? initScreenAttr
      : 'dashboard';

    let createJobTypeTab = 'agency';
    let createJobSubView = 'list';
    let ongoingJobTypeTab = 'agency';
    let ongoingJobSubView = 'list';
    let ongoingIndSubView = 'list';
    let completedJobSubView = 'list';
    let selectedCompletedJob = null;

    let availableForVisits = true;
    try {
      const visRaw = localStorage.getItem(`taaraa_sh_visits_${currentRoleKey}`);
      if (visRaw !== null) availableForVisits = Boolean(JSON.parse(visRaw));
    } catch { }
    let walletTransactions = [];
    try {
      const wtxRaw = localStorage.getItem(`taaraa_wallet_txs_${currentRoleKey}`);
      if (wtxRaw) {
        const parsedTx = JSON.parse(wtxRaw);
        if (Array.isArray(parsedTx)) walletTransactions = parsedTx;
      }
    } catch { }
    let issueReports = [];
    try {
      const issRaw = localStorage.getItem(`taaraa_issue_reports_${currentRoleKey}`);
      if (issRaw) {
        const parsedIss = JSON.parse(issRaw);
        if (Array.isArray(parsedIss)) issueReports = parsedIss;
      }
    } catch { }
    let dbStatus = (S() && S().getLastDbStatus) ? S().getLastDbStatus() : { connected: false, host: 'merscfrtbbufafegohcl.supabase.co', bucket: 'TaaraOS' };
    let interconnectMatrix = (S() && S().getCachedInterconnectMatrix) ? S().getCachedInterconnectMatrix() : null;
    let uploadingSlotKey = null;
    if (currentRoleKey === 'proof-runner' && profile.walletBalance === 45200 && !localStorage.getItem(`taaraa-stakeholder-${currentRoleKey}`)) {
      profile.walletBalance = 12093.2;
    }
    let proofRunnerSubStep = 'overview';
    let proofRunnerIstickerScanned = false;
    let proofRunnerBillboardCaptured = false;
    let proofRunnerScanImage = null;
    let proofRunnerBillboardImage = null;
    let proofRunnerActiveView1 = 'qr-code';
    let randomQrSeed = Math.floor(Math.random() * 999999);
    let proofRunnerSubmissionType = 'proof';
    let proofRunnerIssueType = 'Torn Vinyl / Flex Banner Damage';
    let proofRunnerIssuePhoto = null;
    let proofRunnerIssueDesc = '';
    let attachIssueWithProof = true;

    let completedJobsList = getInitialCompletedJobs(currentRoleKey);
    let completedAgencyJobIds = {};
    try {
      const s = localStorage.getItem(`taaraa_completed_agency_job_ids_${currentRoleKey}`);
      if (s) completedAgencyJobIds = JSON.parse(s);
    } catch { }

    let acceptedAgencyJobIds = {};
    try {
      const aRaw = localStorage.getItem(`taaraa_accepted_agency_job_ids_${currentRoleKey}`);
      if (aRaw) acceptedAgencyJobIds = JSON.parse(aRaw);
    } catch { }
    let activeAgencyJobId = '';

    let activeCompletionProofPhoto = null;
    let activeInstallerProofPhoto = null;
    let jobCompletionProofs = {};
    try {
      const jcp = localStorage.getItem(`taaraa_job_completion_proofs_${currentRoleKey}`);
      if (jcp) jobCompletionProofs = JSON.parse(jcp);
    } catch { }
    let jobInstallerProofs = {};
    try {
      const jip = localStorage.getItem(`taaraa_job_installer_proofs_${currentRoleKey}`);
      if (jip) jobInstallerProofs = JSON.parse(jip);
    } catch { }
    let indCompletionProofs = {};
    try {
      const icp = localStorage.getItem(`taaraa_ind_completion_proofs_${currentRoleKey}`);
      if (icp) indCompletionProofs = JSON.parse(icp);
    } catch { }
    let indInstallerProofs = {};
    try {
      const iip = localStorage.getItem(`taaraa_ind_installer_proofs_${currentRoleKey}`);
      if (iip) indInstallerProofs = JSON.parse(iip);
    } catch { }
    let indCompletionProofPhoto = null;
    let indInstallerProofPhoto = null;

    let customBillboardPhotos = {};
    try {
      const bpRaw = localStorage.getItem(`taaraa_custom_billboard_photos_${currentRoleKey}`);
      if (bpRaw) customBillboardPhotos = JSON.parse(bpRaw);
    } catch { }
    let customBillboardSpecs = {};
    try {
      const bsRaw = localStorage.getItem(`taaraa_custom_billboard_specs_${currentRoleKey}`);
      if (bsRaw) customBillboardSpecs = JSON.parse(bsRaw);
    } catch { }
    let generatingSlot = null;
    let aiGenNotice = '';
    let popUpBar = null;
    let incomingBoardSignal = null;
    try {
      const sigRaw = localStorage.getItem(`taaraa_board_signal_${currentRoleKey}`);
      if (sigRaw) incomingBoardSignal = JSON.parse(sigRaw);
    } catch { }
    let notifOpen = false;
    let readNotifIds = [];
    try {
      const rnRaw = localStorage.getItem(`taaraa_sh_read_notifs_${currentRoleKey}`);
      if (rnRaw) readNotifIds = JSON.parse(rnRaw);
    } catch { }
    const saveReadNotifs = (ids) => {
      readNotifIds = ids;
      S().safeSetStorage(`taaraa_sh_read_notifs_${currentRoleKey}`, ids);
      syncStakeholderStateToDB();
    };

    let individualJobs = [
      {
        id: `IND-${roleMeta.prefix}-8421`,
        customerName: 'Arun Kumar',
        mobile: '+91 98765 43210',
        email: 'arun.kumar@gmail.com',
        location: 'Anna Nagar Second Avenue, Chennai',
        workDetails: 'Star flex frontlit printing, 12 × 8 ft, gloss finish with brass eyelets',
        dueDate: '28 Oct 2026',
        amount: '6,500',
        channel: 'WhatsApp',
        status: 'Payment Pending',
        step: 'pending',
        createdAt: 'Today, 10:15 AM',
      },
      {
        id: `IND-${roleMeta.prefix}-8419`,
        customerName: 'Priya Sundaram',
        mobile: '+91 98400 12345',
        email: 'priya.sundaram@chennaibiz.in',
        location: 'T. Nagar Usman Road, Chennai',
        workDetails: 'Unipole mounting & acrylic signage frame, 15 × 6 ft, safety anchor bolts',
        dueDate: '29 Oct 2026',
        amount: '14,800',
        channel: 'WhatsApp',
        status: 'Payment Confirmed',
        step: 'confirmed',
        createdAt: 'Yesterday, 03:40 PM',
      },
    ];
    try {
      const indRaw = localStorage.getItem(`taaraa_individual_jobs_${currentRoleKey}`);
      if (indRaw) {
        const parsedInd = JSON.parse(indRaw);
        if (Array.isArray(parsedInd) && parsedInd.length) individualJobs = parsedInd;
      }
    } catch { }
    let activeIndividualJob = individualJobs[0];

    const isIndividualJobPaid = (ij) =>
      Boolean(
        ij &&
        (ij.status === 'Completed' ||
          ij.status === 'Payment Paid' ||
          ij.status === 'Payment Confirmed' ||
          ij.paymentState === 'paid')
      );

    const getIndividualRecipient = (ij) =>
      (ij && (ij.sentTo || (ij.channel === 'Mail' ? ij.email || ij.mobile : ij.mobile || ij.email))) || 'Customer';

    const getPipelineRolePhotos = () => {
      const stages = S().getPipelineState().stages || {};
      if (currentRoleKey === 'printer') return { p1: stages.printing?.proofPhoto || null, p2: stages.printing?.installerPhoto || null };
      if (currentRoleKey === 'fabricator') return { p1: stages.fabricator?.proofPhoto || null, p2: stages.fabricator?.handoverPhoto || null };
      if (currentRoleKey === 'logistics') return { p1: stages.logistics?.proofPhoto || null, p2: stages.logistics?.deliveryPhoto || stages.logistics?.handoverPhoto || null };
      if (currentRoleKey === 'installer') return { p1: stages.installing?.proofPhoto || null, p2: stages.installing?.handoverPhoto || null };
      return { p1: stages.campaign?.proofPhoto || null, p2: stages.campaign?.eveningPhoto || null };
    };

    const getProofRunnerStateSnapshot = () => ({
      scanImage: proofRunnerScanImage,
      billboardImage: proofRunnerBillboardImage,
      scanned: proofRunnerIstickerScanned,
      captured: proofRunnerBillboardCaptured,
      activeView1: proofRunnerActiveView1,
    });

    const normalizeImg = (url) => (S().normalizeBoardMediaUrl ? S().normalizeBoardMediaUrl(url) : url || '');

    const restoreActiveJobPhotos = () => {
      const rp = getPipelineRolePhotos();
      activeCompletionProofPhoto = normalizeImg(jobCompletionProofs[activeAgencyJobId] || (activeAgencyJobId === 'agency-ramraj' ? rp.p1 : null)) || null;
      activeInstallerProofPhoto = normalizeImg(jobInstallerProofs[activeAgencyJobId] || (activeAgencyJobId === 'agency-ramraj' ? rp.p2 : null)) || null;
      const indId = activeIndividualJob?.id;
      indCompletionProofPhoto = indId ? (normalizeImg(indCompletionProofs[indId]) || null) : null;
      indInstallerProofPhoto = indId ? (normalizeImg(indInstallerProofs[indId]) || null) : null;
      if (currentRoleKey === 'proof-runner') {
        proofRunnerScanImage = normalizeImg(jobCompletionProofs[activeAgencyJobId] || (activeAgencyJobId === 'agency-ramraj' ? rp.p1 : null)) || null;
        proofRunnerBillboardImage = normalizeImg(jobInstallerProofs[activeAgencyJobId] || (activeAgencyJobId === 'agency-ramraj' ? rp.p2 : null)) || null;
        if (!proofRunnerScanImage && activeAgencyJobId === 'agency-ramraj') {
          try {
            const prsRaw = localStorage.getItem(`taaraa_proof_runner_state_${currentRoleKey}`);
            if (prsRaw) {
              const prs = JSON.parse(prsRaw);
              if (prs.scanImage) proofRunnerScanImage = normalizeImg(prs.scanImage);
              if (!proofRunnerBillboardImage && prs.billboardImage) proofRunnerBillboardImage = normalizeImg(prs.billboardImage);
            }
          } catch { }
        }
        proofRunnerIstickerScanned = Boolean(proofRunnerScanImage);
        proofRunnerBillboardCaptured = Boolean(proofRunnerBillboardImage);
        proofRunnerActiveView1 = proofRunnerScanImage ? 'scan-photo' : 'qr-code';
      }
    };
    restoreActiveJobPhotos();

    const syncStakeholderStateToDB = () => {
      const proofRunnerState = currentRoleKey === 'proof-runner' ? getProofRunnerStateSnapshot() : {};
      S().safeSetStorage(`taaraa-stakeholder-${profile.role}`, profile);
      S().safeSetStorage(`taaraa_completed_jobs_${currentRoleKey}`, completedJobsList);
      S().safeSetStorage(`taaraa_completed_agency_job_ids_${currentRoleKey}`, completedAgencyJobIds);
      S().safeSetStorage(`taaraa_accepted_agency_job_ids_${currentRoleKey}`, acceptedAgencyJobIds);
      S().safeSetStorage(`taaraa_individual_jobs_${currentRoleKey}`, individualJobs);
      S().safeSetStorage(`taaraa_custom_billboard_photos_${currentRoleKey}`, customBillboardPhotos);
      S().safeSetStorage(`taaraa_custom_billboard_specs_${currentRoleKey}`, customBillboardSpecs);
      S().safeSetStorage(`taaraa_job_completion_proofs_${currentRoleKey}`, jobCompletionProofs);
      S().safeSetStorage(`taaraa_job_installer_proofs_${currentRoleKey}`, jobInstallerProofs);
      S().safeSetStorage(`taaraa_ind_completion_proofs_${currentRoleKey}`, indCompletionProofs);
      S().safeSetStorage(`taaraa_ind_installer_proofs_${currentRoleKey}`, indInstallerProofs);
      S().safeSetStorage(`taaraa_sh_read_notifs_${currentRoleKey}`, readNotifIds);
      S().safeSetStorage(`taaraa_sh_visits_${currentRoleKey}`, availableForVisits);
      S().safeSetStorage(`taaraa_wallet_txs_${currentRoleKey}`, walletTransactions);
      S().safeSetStorage(`taaraa_issue_reports_${currentRoleKey}`, issueReports);
      if (currentRoleKey === 'proof-runner') {
        S().safeSetStorage(`taaraa_proof_runner_state_${currentRoleKey}`, proofRunnerState);
      }
      S().syncStakeholderToDb(currentRoleKey, {
        profile,
        jobs: {
          completedJobs: completedJobsList,
          completedAgencyJobIds,
          acceptedAgencyJobIds,
          individualJobs,
          customBillboardPhotos,
          customBillboardSpecs,
          jobCompletionProofs,
          jobInstallerProofs,
          indCompletionProofs,
          indInstallerProofs,
          proofRunnerState,
          readNotifIds,
          availableForVisits,
          walletTransactions,
          issueReports,
        },
      });
    };
    const saveProfile = () => syncStakeholderStateToDB();

    const indForm = {
      customerName: 'Arun Kumar',
      mobile: '+91 98765 43210',
      email: 'customer@example.com',
      location: 'Anna Nagar Second Avenue, Chennai',
      workDetails: '',
      dueDate: '28 Oct 2026',
      amount: '6,500',
      channel: 'WhatsApp',
    };

    const getDefaultAgencyJobs = () => [
      {
        id: 'agency-ramraj',
        jobCode: `JOB-${roleMeta.prefix}-2041`,
        campaignName: 'RAMRAJ Festive Campaign',
        brandName: 'RAMRAJ',
        assetCode: 'CH17-02-001',
        location: 'Panagal Park, T. Nagar, Chennai',
        dueDate: 'Today, 06:00 PM',
        budget: '₹8,500',
        budgetNum: 8500,
        roleScope: {
          printer: 'Flex Printing (40×20ft) • UV Coated',
          fabricator: 'MS Frame Structure & Truss Welding (40×20ft)',
          logistics: 'Flatbed Transport & On-Site Delivery',
          installer: 'Hoarding Erection • Flex Mounting (40×20ft)',
          'proof-runner': 'Verification Visit • Photo & QR Audit',
        },
        proofPhoto: BILLBOARD_SVG,
      },
      {
        id: 'agency-bata',
        jobCode: `JOB-${roleMeta.prefix}-2058`,
        campaignName: 'BATA Outdoor Monsoon Launch',
        brandName: 'Bata',
        assetCode: 'CH12-04-015',
        location: 'Guindy Kathipara Junction, Chennai',
        dueDate: 'Tomorrow, 04:00 PM',
        budget: '₹12,000',
        budgetNum: 12000,
        roleScope: {
          printer: 'Star Flex Printing (30×15ft) • Anti-Glare',
          fabricator: 'Box Framing & LED Housing (30×15ft)',
          logistics: 'Van Transit to Site',
          installer: 'Hoarding Mounting & LED Check',
          'proof-runner': 'Traffic Clearance & Photo Audit',
        },
        proofPhoto: BILLBOARD_SVG,
      },
    ];

    const getAllAgencyJobs = () => {
      const data = S().getDemo();
      const models = S().getDatabaseModels ? S().getDatabaseModels() : null;
      const wfMap = S().getBoardWorkflowState ? S().getBoardWorkflowState() : {};
      const allAssets = (models?.assets && models.assets.length ? models.assets : data.assets) || [];
      const allBrands = (models?.brands && models.brands.length ? models.brands : data.brands) || [];
      const allPartners = (models?.partners && models.partners.length ? models.partners : data.partners) || [];
      const agencyModel = (models?.agency && Object.keys(models.agency).length ? models.agency : data.agency) || {};
      const sourceCampaigns = (models?.campaigns && models.campaigns.length ? models.campaigns : data.campaigns) || [];
      const isRealCamp = (c) => (S().isRealGeneratedCampaign ? S().isRealGeneratedCampaign(c) : Boolean(c && c.id && c.name));

      const isRealThumb = (u) =>
        Boolean(
          u &&
          typeof u === 'string' &&
          !u.startsWith('data:image/svg') &&
          (u.startsWith('http://') || u.startsWith('https://') || u.startsWith('/media/') || u.startsWith('data:image/'))
        );

      const parseSortTs = (v) => {
        if (!v) return 0;
        const t = Date.parse(v);
        return Number.isFinite(t) ? t : 0;
      };

      const dynamicExchangeJobs = sourceCampaigns
        .filter((c) => isRealCamp(c))
        .map((c) => {
          const wfEntry = wfMap[c.id] || null;
          const wfStep = wfEntry?.steps?.[currentRoleKey] || c.workflowModel?.steps?.[currentRoleKey] || null;
          const asset =
            c.assetModel ||
            allAssets.find((a) => (c.assetIds || []).includes(a.id) || (c.assetIds || []).includes(a.code)) ||
            allAssets[0] ||
            null;
          const brandModel =
            c.brandModel ||
            allBrands.find((b) => b && b.name && String(b.name).trim().toLowerCase() === String(c.brand || '').trim().toLowerCase()) ||
            null;
          const partnerModels =
            (Array.isArray(c.partnerModels) && c.partnerModels.length
              ? c.partnerModels
              : allPartners.filter((p) => (c.participants || []).includes(p.id))) || [];
          const assetCode = c.assetCode || asset?.code || asset?.id || 'CH17-02-001';
          const assetArea = c.assetArea || asset?.area || '20 × 10 ft';
          const assetType = c.assetType || asset?.type || c.channel || 'Billboard';
          const mult = currentRoleKey === 'printer' ? 0.18 : currentRoleKey === 'fabricator' ? 0.28 : currentRoleKey === 'logistics' ? 0.12 : currentRoleKey === 'installer' ? 0.22 : 0.08;
          const totalNum = Number(String(c.budget).replace(/[^0-9.]/g, '')) || 25000;
          const budgetNum = Math.max(3500, Math.round(totalNum * mult));
          const rawCode = c.jobCode || wfEntry?.jobCode || `JOB-${c.id.replace(/^CMP-/, '')}`;
          const roleJobCode = rawCode.includes(roleMeta.prefix) ? rawCode : rawCode.replace(/^JOB-/, `JOB-${roleMeta.prefix}-`);
          const storedCr = S().getBrandCreativeForCampaign ? S().getBrandCreativeForCampaign(c.id) : null;
          const creativeUrl = [c.creativeUrl, wfEntry?.creativeUrl, wfEntry?.brandCreativeUrl, storedCr?.imageUrl].find(isRealThumb) || '';
          const isCampCompleted = String(c.status || '').toLowerCase() === 'completed';
          const isStepCompleted = Boolean(wfStep?.status === 'completed' || isCampCompleted);
          const isApprovedInDb = Boolean(
            wfStep?.approved ||
            wfStep?.status === 'accepted' ||
            c.stakeholderApprovals?.[currentRoleKey]?.approved
          );
          const loc = c.location || asset?.location || wfEntry?.location || 'Chennai';
          const sortTime = Math.max(
            parseSortTs(c.pushedToStakeholdersAt),
            parseSortTs(c.updatedAt),
            parseSortTs(c.createdAt),
            parseSortTs(wfEntry?.updatedAt),
            parseSortTs(wfEntry?.createdAt)
          );
          return {
            id: `exchange-${c.id}`,
            campaignId: c.id,
            isAdExchangeCampaign: true,
            pushedToStakeholders: Boolean(c.pushedToStakeholders || String(c.stakeholderStatus || '').toLowerCase() === 'dispatched' || wfEntry),
            jobCode: roleJobCode,
            campaignName: c.name || wfEntry?.campaignName || c.id,
            brandName: c.brand || brandModel?.name || wfEntry?.brandName || 'Brand',
            agencyName: c.agencyName || c.agencyModel?.name || agencyModel.name || wfEntry?.agencyName || 'Kraft Media Solutions',
            assetCode,
            assetName: asset?.name || '',
            assetArea,
            assetType,
            assetModel: asset,
            brandModel,
            partnerModels,
            agencyModel: c.agencyModel || agencyModel,
            location: loc,
            dueDate: c.end ? new Date(c.end).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : 'Tomorrow, 06:00 PM',
            budget: `₹${budgetNum.toLocaleString('en-IN')}`,
            budgetNum,
            creativeUrl,
            isStepCompleted,
            isApprovedInDb,
            createdAt: c.createdAt || wfEntry?.createdAt || '',
            updatedAt: c.pushedToStakeholdersAt || c.updatedAt || wfEntry?.updatedAt || '',
            sortTime,
            roleScope: {
              installer: `${assetType} Erection • Flex Mounting (${assetArea})`,
              printer: `Flex Printing (${assetArea}) • UV Coated`,
              fabricator: `MS Framework & Truss (${assetArea}) • Anti-Rust`,
              logistics: `Transit to ${loc} • Safe Delivery`,
              'proof-runner': `Ground Audit • ${assetType} Inspection`,
            },
            proofPhoto: BILLBOARD_SVG,
            status: c.status || wfStep?.status || 'Pending',
          };
        });

      const existingCampIds = new Set(dynamicExchangeJobs.map((j) => j.campaignId));
      Object.keys(wfMap).forEach((cid) => {
        if (existingCampIds.has(cid)) return;
        const entry = wfMap[cid] || {};
        const pseudo = { id: cid, name: entry.campaignName, brand: entry.brandName };
        if (!isRealCamp(pseudo)) return;
        const st = entry.steps?.[currentRoleKey] || {};
        existingCampIds.add(cid);
        const rawCode = entry.jobCode || `JOB-${cid.replace(/^CMP-/, '')}`;
        const roleJobCode = rawCode.includes(roleMeta.prefix) ? rawCode : rawCode.replace(/^JOB-/, `JOB-${roleMeta.prefix}-`);
        const storedCr = S().getBrandCreativeForCampaign ? S().getBrandCreativeForCampaign(cid) : null;
        const creativeUrl = [entry.creativeUrl, entry.brandCreativeUrl, storedCr?.imageUrl].find(isRealThumb) || '';
        const isStepCompleted = Boolean(st.status === 'completed');
        const isApprovedInDb = Boolean(st.approved || st.status === 'accepted');
        const sortTime = Math.max(parseSortTs(entry.updatedAt), parseSortTs(entry.createdAt));
        dynamicExchangeJobs.push({
          id: `exchange-${cid}`,
          campaignId: cid,
          isAdExchangeCampaign: true,
          pushedToStakeholders: true,
          jobCode: roleJobCode,
          campaignName: entry.campaignName || cid,
          brandName: entry.brandName || 'Brand',
          agencyName: entry.agencyName || agencyModel.name || 'Kraft Media Solutions',
          assetCode: entry.assetCode || allAssets[0]?.code || 'CH17-02-001',
          assetModel: allAssets[0] || null,
          brandModel: null,
          partnerModels: [],
          agencyModel,
          location: entry.location || 'Chennai',
          dueDate: 'Tomorrow, 06:00 PM',
          budget: '₹8,500',
          budgetNum: 8500,
          creativeUrl,
          isStepCompleted,
          isApprovedInDb,
          createdAt: entry.createdAt || '',
          updatedAt: entry.updatedAt || '',
          sortTime,
          roleScope: {
            installer: `Hoarding Erection • ${entry.campaignName || cid}`,
            printer: `Flex Printing • ${entry.campaignName || cid}`,
            fabricator: `MS Framework & Truss • ${entry.campaignName || cid}`,
            logistics: `Transit & Site Delivery • ${entry.campaignName || cid}`,
            'proof-runner': `Ground Audit & Field Visit • ${entry.campaignName || cid}`,
          },
          proofPhoto: BILLBOARD_SVG,
          status: st.status || 'pending',
        });
      });

      dynamicExchangeJobs.sort((a, b) => (b.sortTime || 0) - (a.sortTime || 0));
      return dynamicExchangeJobs;
    };

    const getJobCampaignId = (job) => {
      if (!job) return null;
      if (job.campaignId) return job.campaignId;
      if (job.id === 'agency-ramraj') return 'CMP-004';
      if (job.id === 'agency-bata') return 'CMP-002';
      return null;
    };

    const getBoardDispatchedForJob = (job) => {
      const cid = getJobCampaignId(job);
      return S().getBoardSignalForJob ? S().getBoardSignalForJob(currentRoleKey, cid, job?.jobCode) : null;
    };

    const isSupabaseImage = (url) =>
      Boolean(
        url &&
        ((S().isSupabaseStorageUrl && S().isSupabaseStorageUrl(url)) ||
          String(url).includes('.supabase.co/storage/v1/object/public/') ||
          String(url).includes('/storage/v1/object/public/TaaraOS/'))
      );

    const autoPlaceBoardSupabaseImages = () => {
      const jobs = getAllAgencyJobs();
      const curJob = jobs.find((j) => j.id === activeAgencyJobId) || jobs[0];
      let jobCompChanged = false;
      let jobInstChanged = false;
      let indCompChanged = false;
      let indInstChanged = false;

      if (curJob) {
        const bSig = getBoardDispatchedForJob(curJob);
        if (bSig) {
          const s1 = normalizeImg(bSig.space1Image || bSig.image || null) || null;
          const s2 = normalizeImg(bSig.space2Image || bSig.image || null) || null;
          if (s1 && (activeCompletionProofPhoto !== s1 || jobCompletionProofs[curJob.id] !== s1)) {
            activeCompletionProofPhoto = s1;
            jobCompletionProofs[curJob.id] = s1;
            jobCompChanged = true;
          }
          if (s2 && (activeInstallerProofPhoto !== s2 || jobInstallerProofs[curJob.id] !== s2)) {
            activeInstallerProofPhoto = s2;
            jobInstallerProofs[curJob.id] = s2;
            jobInstChanged = true;
          }
          if (currentRoleKey === 'proof-runner') {
            if (s1) {
              proofRunnerScanImage = s1;
              proofRunnerIstickerScanned = true;
              proofRunnerActiveView1 = 'scan-photo';
            }
            if (s2) {
              proofRunnerBillboardImage = s2;
              proofRunnerBillboardCaptured = true;
            }
          }
        }
      }

      if (activeIndividualJob && activeIndividualJob.id && S().getBoardSignalForJob) {
        const bSigInd = S().getBoardSignalForJob(currentRoleKey, null, activeIndividualJob.id);
        if (bSigInd) {
          const is1 = normalizeImg(bSigInd.space1Image || bSigInd.image || null) || null;
          const is2 = normalizeImg(bSigInd.space2Image || bSigInd.image || null) || null;
          if (is1 && (indCompletionProofPhoto !== is1 || indCompletionProofs[activeIndividualJob.id] !== is1)) {
            indCompletionProofPhoto = is1;
            indCompletionProofs[activeIndividualJob.id] = is1;
            indCompChanged = true;
          }
          if (is2 && (indInstallerProofPhoto !== is2 || indInstallerProofs[activeIndividualJob.id] !== is2)) {
            indInstallerProofPhoto = is2;
            indInstallerProofs[activeIndividualJob.id] = is2;
            indInstChanged = true;
          }
        }
      }

      if (jobCompChanged) S().safeSetStorage(`taaraa_job_completion_proofs_${currentRoleKey}`, jobCompletionProofs);
      if (jobInstChanged) S().safeSetStorage(`taaraa_job_installer_proofs_${currentRoleKey}`, jobInstallerProofs);
      if (indCompChanged) S().safeSetStorage(`taaraa_ind_completion_proofs_${currentRoleKey}`, indCompletionProofs);
      if (indInstChanged) S().safeSetStorage(`taaraa_ind_installer_proofs_${currentRoleKey}`, indInstallerProofs);
    };

    const refreshSupabaseImagesForActiveJob = async (forceRefresh) => {
      if (!S().fetchSupabaseImagesForJob) return;
      const curJob = getAllAgencyJobs().find((j) => j.id === activeAgencyJobId) || getAllAgencyJobs()[0];
      const cid = curJob ? getJobCampaignId(curJob) : '';
      const res = await S().fetchSupabaseImagesForJob(currentRoleKey, cid || '', Boolean(forceRefresh));
      if (res && res.success) {
        syncBoardAcceptedJobs();
        autoPlaceBoardSupabaseImages();
        draw();
      }
    };

    const syncBoardAcceptedJobs = () => {
      let updated = false;
      try {
        const storedAcc = JSON.parse(localStorage.getItem(`taaraa_accepted_agency_job_ids_${currentRoleKey}`) || '{}');
        if (storedAcc && typeof storedAcc === 'object') {
          Object.keys(storedAcc).forEach((k) => {
            if (storedAcc[k] && !acceptedAgencyJobIds[k]) {
              acceptedAgencyJobIds[k] = true;
            }
          });
        }
        const storedComp = JSON.parse(localStorage.getItem(`taaraa_completed_agency_job_ids_${currentRoleKey}`) || '{}');
        if (storedComp && typeof storedComp === 'object') {
          Object.keys(storedComp).forEach((k) => {
            if (storedComp[k] && !completedAgencyJobIds[k]) {
              completedAgencyJobIds[k] = true;
            }
          });
        }
      } catch {}
      getAllAgencyJobs().forEach((j) => {
        if (j.isApprovedInDb && !j.isStepCompleted && !completedAgencyJobIds[j.id]) {
          if (!acceptedAgencyJobIds[j.id]) {
            acceptedAgencyJobIds[j.id] = true;
            updated = true;
          }
        }
        const bSig = getBoardDispatchedForJob(j);
        if (bSig && (bSig.space1Image || bSig.image) && bSig.status !== 'completed' && !j.isStepCompleted && !completedAgencyJobIds[j.id]) {
          if (!acceptedAgencyJobIds[j.id]) {
            acceptedAgencyJobIds[j.id] = true;
            updated = true;
          }
        }
      });
      if (updated) S().safeSetStorage(`taaraa_accepted_agency_job_ids_${currentRoleKey}`, acceptedAgencyJobIds);
    };
    syncBoardAcceptedJobs();
    autoPlaceBoardSupabaseImages();

    try {
      const urlParams = new URLSearchParams(window.location.search);
      const paramCampId = urlParams.get('campaignId');
      const openJobFlag = urlParams.get('openJob');
      if (paramCampId) {
        const match = getAllAgencyJobs().find((j) => getJobCampaignId(j) === paramCampId || j.campaignId === paramCampId);
        if (match) {
          if (!acceptedAgencyJobIds[match.id] && !completedAgencyJobIds[match.id]) {
            acceptedAgencyJobIds[match.id] = true;
            S().safeSetStorage(`taaraa_accepted_agency_job_ids_${currentRoleKey}`, acceptedAgencyJobIds);
          }
          activeAgencyJobId = match.id;
          if (openJobFlag === '1') {
            activeScreen = 'ongoing-job';
            ongoingJobTypeTab = 'agency';
            ongoingJobSubView = 'details';
            if (currentRoleKey === 'proof-runner') proofRunnerSubStep = 'scanner';
          }
          restoreActiveJobPhotos();
          autoPlaceBoardSupabaseImages();
          if (!isSupabaseImage(activeCompletionProofPhoto) || !isSupabaseImage(activeInstallerProofPhoto)) {
            refreshSupabaseImagesForActiveJob(false);
          }
        }
      }
    } catch { }

    const triggerPopUp = (payload) => {
      popUpBar = payload;
      draw();
      setTimeout(() => {
        if (popUpBar === payload) {
          popUpBar = null;
          draw();
        }
      }, 6500);
    };

    const handleSubmitAgencyCompletion = (job) => {
      if (!activeCompletionProofPhoto || !activeInstallerProofPhoto) return;
      jobCompletionProofs[job.id] = activeCompletionProofPhoto;
      jobInstallerProofs[job.id] = activeInstallerProofPhoto;
      profile.walletBalance = Math.round((Number(profile.walletBalance || 0) + Number(job.budgetNum || 0)) * 100) / 100;
      const creditTx = {
        id: `txn_${Date.now()}`,
        role: currentRoleKey,
        type: 'credit',
        amount: Number(job.budgetNum || 0),
        balanceAfter: profile.walletBalance,
        jobCode: job.jobCode,
        note: `Agency payout: ${job.campaignName}`,
        status: 'Completed',
        createdAt: new Date().toISOString(),
      };
      walletTransactions = [creditTx, ...walletTransactions].slice(0, 100);
      saveProfile();
      if (S().recordWalletTransactionInDb) {
        S().recordWalletTransactionInDb(creditTx);
      }

      const now = new Date();
      const timeStr = now.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) + ' • ' + now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      const newEntry = {
        id: job.id,
        type: 'agency',
        jobCode: job.jobCode,
        assetCode: job.assetCode,
        campaignName: job.campaignName,
        brandName: job.brandName || 'RAMRAJ',
        location: job.location,
        completedAt: timeStr,
        amount: job.budget,
        status: 'Completed',
        specs: job.roleScope[currentRoleKey] || `${profile.roleLabel} verified execution`,
        space1Proof: activeCompletionProofPhoto,
        space2Proof: activeInstallerProofPhoto,
        assignedParty: profile.businessName,
        notes: `${profile.roleLabel} (${profile.businessName}) completed execution proofs for ${job.campaignName}. Settlement released.`,
      };
      completedJobsList = [newEntry, ...completedJobsList.filter((c) => c.id !== job.id)];
      S().safeSetStorage(`taaraa_completed_jobs_${currentRoleKey}`, completedJobsList);
      completedAgencyJobIds[job.id] = true;
      S().safeSetStorage(`taaraa_completed_agency_job_ids_${currentRoleKey}`, completedAgencyJobIds);
      syncStakeholderStateToDB();

      S().recordProofInDb({ role: currentRoleKey, slot: 1, imageUrl: activeCompletionProofPhoto, jobCode: job.jobCode, note: `Completed ${job.jobCode} Space 1` });
      S().recordProofInDb({ role: currentRoleKey, slot: 2, imageUrl: activeInstallerProofPhoto, jobCode: job.jobCode, note: `Completed ${job.jobCode} Space 2` });
      S().recordWorkflowEventInDb({
        eventType: 'JOB_COMPLETED',
        role: currentRoleKey,
        jobCode: job.jobCode,
        campaignId: job.campaignId,
        brand: job.brandName,
        details: { budget: job.budget, businessName: profile.businessName },
      });
      S().recordStakeholderCompletion(currentRoleKey, {
        proofPhoto: activeCompletionProofPhoto,
        installerPhoto: activeInstallerProofPhoto,
        secondPhoto: activeInstallerProofPhoto,
        jobCode: job.jobCode,
      });
      if (currentRoleKey === 'installer' && S().saveDailyProofToBoard) {
        const cid = getJobCampaignId(job);
        if (activeInstallerProofPhoto) {
          S().saveDailyProofToBoard({
            campaignId: cid,
            day: 1,
            slot: 1,
            slotKey: 'iboxMorning',
            imageUrl: activeInstallerProofPhoto,
            jobCode: job.jobCode,
            brandName: job.brandName,
            campaignName: job.campaignName,
            location: job.location,
          });
        }
        if (activeCompletionProofPhoto) {
          S().saveDailyProofToBoard({
            campaignId: cid,
            day: 1,
            slot: 2,
            slotKey: 'iboxEvening',
            imageUrl: activeCompletionProofPhoto,
            jobCode: job.jobCode,
            brandName: job.brandName,
            campaignName: job.campaignName,
            location: job.location,
          });
        }
      }
      if (S().completeModuleStepInSupabase) {
        S().completeModuleStepInSupabase({
          campaignId: getJobCampaignId(job),
          role: currentRoleKey,
          jobCode: job.jobCode,
          campaignName: job.campaignName,
          brandName: job.brandName,
          location: job.location,
          space1Image: activeCompletionProofPhoto,
          space2Image: activeInstallerProofPhoto,
          completedBy: profile.businessName,
          completedAt: timeStr,
          payoutAmount: Number(job.budgetNum || 0),
          balanceAfter: profile.walletBalance,
        });
      }
      if (S().markBoardProcessCompleted) {
        S().markBoardProcessCompleted(getJobCampaignId(job), currentRoleKey, {
          jobCode: job.jobCode,
          campaignName: job.campaignName,
          brandName: job.brandName,
          space1Image: activeCompletionProofPhoto,
          space2Image: activeInstallerProofPhoto,
          completedBy: profile.businessName,
          completedAt: timeStr,
        });
      }

      ongoingJobSubView = 'proof-accepted';
      triggerPopUp({
        title: 'Job Completed & Settled',
        code: job.jobCode,
        asset: job.assetCode,
        badge: 'COMPLETED',
        message: `${job.campaignName} proofs submitted. Payout of ${job.budget} released into your wallet.`,
        amount: job.budget,
        actionText: 'View in Completed Jobs',
        onAction: () => {
          activeScreen = 'completed-job';
          completedJobSubView = 'list';
          draw();
        },
      });
    };

    const handleSubmitIndCompletion = (indJob) => {
      if (!indCompletionProofPhoto || !indInstallerProofPhoto) return;
      const amtNum = Number(String(indJob.amount || 0).replace(/[^0-9.]/g, '')) || 0;
      profile.walletBalance = Math.round((Number(profile.walletBalance || 0) + amtNum) * 100) / 100;
      const indCreditTx = {
        id: `txn_${Date.now()}`,
        role: currentRoleKey,
        type: 'credit',
        amount: amtNum,
        balanceAfter: profile.walletBalance,
        jobCode: indJob.id,
        note: `Individual order payout: ${indJob.customerName}`,
        status: 'Completed',
        createdAt: new Date().toISOString(),
      };
      walletTransactions = [indCreditTx, ...walletTransactions].slice(0, 100);
      saveProfile();
      if (S().recordWalletTransactionInDb) {
        S().recordWalletTransactionInDb(indCreditTx);
      }
      S().recordProofInDb({ role: currentRoleKey, slot: 1, imageUrl: indCompletionProofPhoto, jobCode: indJob.id, note: `Individual ${indJob.id} Space 1` });
      S().recordProofInDb({ role: currentRoleKey, slot: 2, imageUrl: indInstallerProofPhoto, jobCode: indJob.id, note: `Individual ${indJob.id} Space 2` });
      individualJobs = individualJobs.map((j) =>
        j.id === indJob.id ? { ...j, status: 'Completed', step: 'details', proofImage: indCompletionProofPhoto, installerProofImage: indInstallerProofPhoto } : j
      );
      activeIndividualJob = { ...indJob, status: 'Completed', proofImage: indCompletionProofPhoto, installerProofImage: indInstallerProofPhoto };
      const now = new Date();
      const timeStr = now.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) + ' • ' + now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      completedJobsList = [
        {
          id: indJob.id,
          type: 'individual',
          jobCode: indJob.id,
          campaignName: `Order: ${indJob.customerName}`,
          brandName: indJob.customerName,
          customerName: indJob.customerName,
          location: indJob.location,
          completedAt: timeStr,
          amount: `₹${indJob.amount}`,
          status: 'Completed',
          specs: indJob.workDetails,
          space1Proof: indCompletionProofPhoto,
          space2Proof: indInstallerProofPhoto,
          notes: 'Direct customer work order executed and verified.',
        },
        ...completedJobsList.filter((c) => c.id !== indJob.id),
      ];
      S().safeSetStorage(`taaraa_completed_jobs_${currentRoleKey}`, completedJobsList);
      syncStakeholderStateToDB();
      S().recordWorkflowEventInDb({ eventType: 'INDIVIDUAL_JOB_COMPLETED', role: currentRoleKey, jobCode: indJob.id, details: { amount: indJob.amount } });
      triggerPopUp({
        title: 'Individual Order Completed!',
        code: indJob.id,
        asset: indJob.customerName,
        badge: 'SETTLED',
        message: `Proof submitted for ${indJob.customerName}. Payout of ₹${indJob.amount} credited.`,
        amount: `₹${indJob.amount}`,
        actionText: 'View in Completed Jobs →',
        onAction: () => {
          activeScreen = 'completed-job';
          completedJobSubView = 'list';
          draw();
        },
      });
    };

    const renderInterconnectedPipelineBar = (campaignId, jobObj) => {
      const cid = campaignId || getJobCampaignId(jobObj);
      const wfMap = S().getBoardWorkflowState ? S().getBoardWorkflowState() : {};
      const entry = (cid && wfMap[cid]) || (interconnectMatrix?.campaigns || []).find((c) => c.campaignId === cid) || null;
      const seq = S().BOARD_PROCESS_SEQUENCE || [
        { step: 1, role: 'fabricator', label: 'Fabricator', processLabel: 'Process 1' },
        { step: 2, role: 'printer', label: 'Printer', processLabel: 'Process 2' },
        { step: 3, role: 'logistics', label: 'Logistics', processLabel: 'Process 3' },
        { step: 4, role: 'installer', label: 'Installer', processLabel: 'Process 4' },
        { step: 5, role: 'proof-runner', label: 'Proof Runner', processLabel: 'Process 5' },
      ];
      const getStepInfo = (rk) => {
        if (!entry) return { status: 'pending' };
        if (Array.isArray(entry.steps)) return entry.steps.find((s) => s.role === rk) || { status: 'pending' };
        return (entry.steps && entry.steps[rk]) || { status: 'pending' };
      };
      const curIdx = seq.findIndex((m) => m.role === currentRoleKey);
      const prevMeta = curIdx > 0 ? seq[curIdx - 1] : null;
      const nextMeta = curIdx >= 0 && curIdx + 1 < seq.length ? seq[curIdx + 1] : null;
      const prevStep = prevMeta ? getStepInfo(prevMeta.role) : null;
      const curStep = getStepInfo(currentRoleKey);
      const prevS1 = normalizeImg(curStep?.previousSpace1Image || prevStep?.space1Image);
      const prevS2 = normalizeImg(curStep?.previousSpace2Image || prevStep?.space2Image);
      const doneSteps = seq.filter((m) => String(getStepInfo(m.role)?.status || '').toLowerCase() === 'completed').length;
      const pct = Math.round((doneSteps / seq.length) * 100);

      return `
        <div style="background:#fff;border:1px solid #cbd5e1;border-radius:16px;padding:16px;margin-bottom:18px;box-shadow:0 1px 3px rgba(15,23,42,.04)">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:12px">
            <div style="display:flex;align-items:center;gap:8px">
              <span style="width:28px;height:28px;border-radius:8px;background:#eff6ff;color:#1d4ed8;display:inline-flex;align-items:center;justify-content:center">${global.icon('git-merge', 15)}</span>
              <div>
                <strong style="font-size:13px;color:#0f172a;display:block">Supabase Cross-Module Pipeline (${doneSteps}/${seq.length} Modules • ${pct}%)</strong>
                <span style="font-size:11px;color:#64748b">Live sequential interconnect across Fabricator → Printer → Logistics → Installer → Proof Runner</span>
              </div>
            </div>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
              ${nextMeta ? `<button type="button" class="btn-outline-back" data-handoff-next="${esc(cid || '')}" data-handoff-to="${esc(nextMeta.role)}" style="font-size:11px;padding:5px 10px;border-color:#93c5fd;color:#1d4ed8;background:#eff6ff">Hand Off → ${esc(nextMeta.label)}</button>` : ''}
              <button type="button" class="btn-outline-back" data-go="interconnect" style="font-size:11px;padding:5px 10px">View Matrix</button>
            </div>
          </div>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px">
            ${seq.map((m) => {
              const st = getStepInfo(m.role);
              const status = String(st?.status || 'pending').toLowerCase();
              const isCurrent = m.role === currentRoleKey;
              const isDone = status === 'completed';
              const isReady = status === 'dispatched' || status === 'ready_for_work' || status === 'uploaded';
              const boxStyle = isDone
                ? 'background:#ecfdf5;border-color:#6ee7b7;color:#065f46'
                : isCurrent
                  ? 'background:#eff6ff;border-color:#3b82f6;color:#1e3a8a;box-shadow:0 0 0 2px rgba(59,130,246,0.15)'
                  : isReady
                    ? 'background:#fffbeb;border-color:#fcd34d;color:#92400e'
                    : 'background:#f8fafc;border-color:#e2e8f0;color:#475569';
              const badge = isDone ? '✓ Done' : isReady ? '● Ready' : 'Pending';
              const href = `/portal/${m.role}${cid ? `?campaignId=${encodeURIComponent(cid)}&openJob=1` : ''}`;
              return `<a href="${href}" style="text-decoration:none;border:1px solid;border-radius:10px;padding:9px 10px;display:flex;flex-direction:column;gap:3px;${boxStyle}">
                <div style="display:flex;justify-content:space-between;align-items:center;font-size:10px;font-weight:800">
                  <span>STEP ${m.step}</span>
                  <span>${badge}</span>
                </div>
                <strong style="font-size:12px">${esc(m.label)}${isCurrent ? ' (You)' : ''}</strong>
                <span style="font-size:10px;opacity:0.8">${esc(st?.completedBy || (st?.handedOffFrom ? `From ${st.handedOffFrom}` : m.processLabel))}</span>
              </a>`;
            }).join('')}
          </div>
          ${prevMeta && (prevStep?.status === 'completed' || prevS1 || prevS2)
            ? `<div style="margin-top:12px;padding:10px 12px;border-radius:10px;background:#f0fdf4;border:1px solid #bbf7d0;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap">
                <div style="font-size:11.5px;color:#166534">
                  <strong>✓ Upstream Handoff from ${esc(prevMeta.label)}</strong>
                  <div style="font-size:11px;color:#15803d">${esc(prevStep?.completedBy ? `Verified by ${prevStep.completedBy}` : 'Verified in Supabase')} ${esc(prevStep?.completedAt ? `• ${prevStep.completedAt}` : '')}</div>
                </div>
                <div style="display:flex;gap:6px">
                  ${prevS1 ? `<img src="${esc(prevS1)}" alt="${esc(prevMeta.label)} Proof 1" data-zoom-img="${esc(prevS1)}" style="width:46px;height:36px;object-fit:cover;border-radius:6px;border:1px solid #86efac;cursor:pointer" />` : ''}
                  ${prevS2 ? `<img src="${esc(prevS2)}" alt="${esc(prevMeta.label)} Proof 2" data-zoom-img="${esc(prevS2)}" style="width:46px;height:36px;object-fit:cover;border-radius:6px;border:1px solid #86efac;cursor:pointer" />` : ''}
                </div>
              </div>`
            : ''
          }
        </div>
      `;
    };

    const renderAwaitingBoardNotice = (cid) => {
      return `
        <div class="board-reflected-panel" style="border-color:#fde68a;background:#fffbeb">
          <div class="board-reflected-head" style="margin-bottom:0">
            <div>
              <strong style="font-size:13px;color:#92400e;display:block">Awaiting Space 1 &amp; Space 2 proof images</strong>
              <span style="font-size:12px;color:#b45309">Proof images appear automatically in Space 1 &amp; Space 2 once ready.</span>
            </div>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
              <button type="button" class="btn-outline-back" data-sync-supabase style="background:#fff;border-color:#d97706;color:#92400e;cursor:pointer;white-space:nowrap">↻ Refresh Images</button>
            </div>
          </div>
        </div>
      `;
    };

    const renderDualProofSection = (jobId, jobCode, budget, isIndividual, jobObj) => {
      const p1 = isIndividual ? indCompletionProofPhoto : activeCompletionProofPhoto;
      const p2 = isIndividual ? indInstallerProofPhoto : activeInstallerProofPhoto;
      const bothReady = Boolean(p1 && p2);
      const anySupabase = isSupabaseImage(p1) || isSupabaseImage(p2);
      const cid = isIndividual ? null : getJobCampaignId(jobObj);

      return `
        <div class="submit-proof-box dual-proof-box">
          <div class="submit-proof-header">
            <div class="submit-proof-title-wrap">
              <div class="submit-proof-icon-circle">${global.icon('shield-check', 20)}</div>
              <div>
                <h3>Dual Proof Verification</h3>
                <p style="margin:2px 0 0">${esc(profile.roleLabel)} • ${esc(jobCode)} • ${esc(budget)}</p>
              </div>
            </div>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
              <button type="button" class="btn-outline-back" data-sync-supabase style="font-size:11px;padding:4px 10px;cursor:pointer;white-space:nowrap">↻ Refresh</button>
              <span style="font-size:11px;font-weight:700;padding:4px 10px;border-radius:999px;border:1px solid;${bothReady ? 'color:#047857;background:#ecfdf5;border-color:#a7f3d0' : 'color:#b45309;background:#fffbeb;border-color:#fde68a'}">
                ${bothReady ? '✓ 2/2 Ready' : 'Awaiting Proof Images'}
              </span>
            </div>
          </div>
          ${!bothReady ? renderAwaitingBoardNotice(cid) : ''}
          ${aiGenNotice ? `<div style="margin-bottom:12px;padding:10px 12px;border-radius:8px;background:#ecfdf5;border:1px solid #a7f3d0;color:#065f46;font-size:12px;font-weight:600">${esc(aiGenNotice)}</div>` : ''}
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;margin-bottom:16px">
            <div class="dual-proof-card dual-proof-card-completed">
              <div class="dual-proof-card-header">
                <div style="display:flex;align-items:center;gap:8px">
                  <span class="dual-proof-step-badge step-completed">SPACE 1</span>
                  <strong style="font-size:12px;color:#1e293b">${esc(roleCopy.s1Title)}</strong>
                </div>
                <span style="font-size:10px;font-weight:700;padding:2px 8px;border-radius:999px;background:${p1 ? '#d1fae5;color:#065f46' : '#fef3c7;color:#92400e'}">${p1 ? '✓ Verified' : 'Required'}</span>
              </div>
              ${p1
          ? `<div class="dual-proof-frame-active" style="position:relative">
                      <img src="${esc(p1)}" alt="Space 1 Proof Preview" data-zoom-img="${esc(p1)}" style="cursor:pointer" />
                      <div style="position:absolute;bottom:8px;left:8px;right:8px;background:rgba(255,255,255,0.95);padding:6px 10px;border-radius:6px;font-size:10px;display:flex;justify-content:space-between;align-items:center;gap:6px">
                        <span>${esc(jobCode)} • Space 1 ${isSupabaseImage(p1) ? '• Supabase' : ''}</span>
                        <div style="display:flex;align-items:center;gap:6px">
                          <label style="color:#1d4ed8;font-weight:700;cursor:pointer;margin:0">Replace<input type="file" accept="image/*" data-upload-proof-slot="1" data-is-ind="${isIndividual ? '1' : '0'}" style="display:none" /></label>
                          <span style="color:#047857;font-weight:700">✓ Verified</span>
                        </div>
                      </div>
                    </div>`
          : `<div class="dual-proof-frame-empty" style="position:relative">
                      ${global.icon('camera', 28)}
                      <strong style="font-size:12px;color:#334155;display:block;margin-top:6px">${uploadingSlotKey === `${isIndividual ? 'ind' : 'ag'}-1` ? 'Uploading to Supabase...' : 'Space 1: Awaiting Proof Image'}</strong>
                      <label class="btn-outline-back" style="margin-top:10px;display:inline-flex;align-items:center;gap:6px;font-size:11px;padding:6px 12px;cursor:pointer">
                        ${global.icon('upload', 13)} <span>Upload to Supabase</span>
                        <input type="file" accept="image/*" data-upload-proof-slot="1" data-is-ind="${isIndividual ? '1' : '0'}" style="display:none" />
                      </label>
                    </div>`
        }
            </div>
            <div class="dual-proof-card dual-proof-card-installer">
              <div class="dual-proof-card-header">
                <div style="display:flex;align-items:center;gap:8px">
                  <span class="dual-proof-step-badge step-installer">SPACE 2</span>
                  <strong style="font-size:12px;color:#1e293b">${esc(roleCopy.s2Title)}</strong>
                </div>
                <span style="font-size:10px;font-weight:700;padding:2px 8px;border-radius:999px;background:${p2 ? '#dbeafe;color:#1e40af' : '#fef3c7;color:#92400e'}">${p2 ? '✓ Verified' : 'Required'}</span>
              </div>
              ${p2
          ? `<div class="dual-proof-frame-active" style="border-color:#3b82f6;position:relative">
                      <img src="${esc(p2)}" alt="Space 2 Proof Preview" data-zoom-img="${esc(p2)}" style="cursor:pointer" />
                      <div style="position:absolute;bottom:8px;left:8px;right:8px;background:rgba(255,255,255,0.95);padding:6px 10px;border-radius:6px;font-size:10px;display:flex;justify-content:space-between;align-items:center;gap:6px">
                        <span>${esc(jobCode)} • Space 2 ${isSupabaseImage(p2) ? '• Supabase' : ''}</span>
                        <div style="display:flex;align-items:center;gap:6px">
                          <label style="color:#1d4ed8;font-weight:700;cursor:pointer;margin:0">Replace<input type="file" accept="image/*" data-upload-proof-slot="2" data-is-ind="${isIndividual ? '1' : '0'}" style="display:none" /></label>
                          <span style="color:#047857;font-weight:700">✓ Verified</span>
                        </div>
                      </div>
                    </div>`
          : `<div class="dual-proof-frame-empty" style="background:rgba(239,246,255,0.4);border-color:rgba(147,197,253,0.8);position:relative">
                      ${global.icon('hard-hat', 28)}
                      <strong style="font-size:12px;color:#334155;display:block;margin-top:6px">${uploadingSlotKey === `${isIndividual ? 'ind' : 'ag'}-2` ? 'Uploading to Supabase...' : 'Space 2: Awaiting Proof Image'}</strong>
                      <label class="btn-outline-back" style="margin-top:10px;display:inline-flex;align-items:center;gap:6px;font-size:11px;padding:6px 12px;cursor:pointer">
                        ${global.icon('upload', 13)} <span>Upload to Supabase</span>
                        <input type="file" accept="image/*" data-upload-proof-slot="2" data-is-ind="${isIndividual ? '1' : '0'}" style="display:none" />
                      </label>
                    </div>`
        }
            </div>
          </div>
          ${bothReady
          ? `<button type="button" class="btn-emerald-primary upload-btn-trigger" style="width:100%;padding:14px;font-size:14px;font-weight:700;display:flex;align-items:center;justify-content:center;gap:8px" data-submit-both="${isIndividual ? 'ind' : 'agency'}">
                  ${global.icon('shield-check', 18)} <span>Submit Proofs (${esc(budget)})</span> ${global.icon('arrow-right', 16)}
                </button>`
          : `<button type="button" disabled class="btn-disabled-submit">${global.icon('shield-check', 16)} <span>Awaiting Space 1 &amp; Space 2 Proof Images</span></button>`
        }
        </div>
      `;
    };

    const renderBillboardCard = (jobId, jobCode, campaignName, locationName, assetCode, isIndividual, brandName, campaignId) => {
      const brandCreative = S().getBrandCreativeForCampaign({ campaignId, brandName, campaignName });
      const spec = customBillboardSpecs[jobId];
      const imgUrl = brandCreative?.imageUrl || BILLBOARD_SVG;
      const hasUploadedCreative = Boolean(brandCreative?.imageUrl);
      const displayBrand = brandName || campaignName || 'Brand';

      return `
        <div class="billboard-preview-card" style="border:1px solid #e2e8f0;border-radius:16px;background:#fff;padding:16px;margin:16px 0;box-shadow:0 1px 3px rgba(0,0,0,.05)">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:12px;flex-wrap:wrap">
            <div style="display:flex;align-items:center;gap:8px">
              <div style="width:32px;height:32px;border-radius:8px;background:#eff6ff;border:1px solid #bfdbfe;display:flex;align-items:center;justify-content:center;color:#1d4ed8">${global.icon('image', 16)}</div>
              <div>
                <h4 style="font-size:12px;font-weight:700;text-transform:uppercase;color:#1e293b;margin:0">Billboard Asset &amp; Creative Work Order</h4>
                <p style="font-size:11px;color:#64748b;margin:0">Uploaded brand creative from Review &amp; Pay for ${esc(displayBrand)}</p>
              </div>
            </div>
            ${hasUploadedCreative
          ? `<span style="font-size:10px;font-weight:700;color:#047857;background:#ecfdf5;border:1px solid #a7f3d0;padding:4px 10px;border-radius:999px">${global.icon('check-circle-2', 12)} ${esc(displayBrand)} Brand Creative</span>`
          : `<span style="font-size:10px;font-weight:700;color:#92400e;background:#fef3c7;border:1px solid #fde68a;padding:4px 10px;border-radius:999px">Awaiting Brand Creative Upload</span>`
        }
          </div>
          <div style="position:relative;border-radius:12px;overflow:hidden;background:#0f172a;border:1px solid #e2e8f0">
            <img src="${esc(imgUrl)}" alt="${esc(displayBrand)} Creative" style="width:100%;max-height:360px;object-fit:contain;background:#0f172a;cursor:pointer;display:block" data-zoom-img="${esc(imgUrl)}" />
            <div style="position:absolute;top:10px;left:10px;display:flex;flex-wrap:wrap;gap:6px;pointer-events:none">
              <span style="background:rgba(0,0,0,0.75);color:#fff;font-size:10px;font-family:monospace;padding:4px 10px;border-radius:6px">${global.icon('map-pin', 11)} ${esc(spec?.locationName || locationName || 'Panagal Park, Chennai')}</span>
              <span style="background:rgba(0,0,0,0.75);color:#fff;font-size:10px;font-family:monospace;padding:4px 10px;border-radius:6px">🏷️ ${esc(spec ? `${spec.assetCode} • ${spec.structureType}` : `${assetCode} • Unipole Hoarding`)}</span>
            </div>
            <div style="position:absolute;bottom:10px;left:10px;right:10px;display:flex;justify-content:space-between;align-items:center;gap:8px;pointer-events:none">
              <span style="background:rgba(0,0,0,0.72);color:#e2e8f0;font-size:10px;font-family:monospace;padding:3px 8px;border-radius:4px">${esc(brandCreative?.fileName ? `${brandCreative.fileName} • 40 × 20 ft` : '40 × 20 ft • Frontlit Flex • Daylight Commercial Sightline')}</span>
              <span style="background:rgba(5,150,105,0.9);color:#fff;font-size:10px;font-weight:700;padding:3px 8px;border-radius:4px">Click to inspect</span>
            </div>
          </div>
        </div>
      `;
    };

    const getMergedCompletedJobs = () => {
      const boardItems = S().getAllBoardImagesForRole ? S().getAllBoardImagesForRole(currentRoleKey) : [];
      const extraBoardCompleted = boardItems
        .filter((it) => it.status === 'completed')
        .filter((it) => !completedJobsList.some((c) => c.id === `exchange-${it.campaignId}` || c.id === it.campaignId || c.jobCode === it.jobCode))
        .map((it) => ({
          id: `exchange-${it.campaignId}`,
          type: 'agency',
          jobCode: it.jobCode,
          assetCode: 'CH17-02-001',
          campaignName: it.campaignName,
          brandName: it.brandName,
          location: it.location || 'Chennai',
          completedAt: it.uploadedAt || 'Verified',
          amount: '₹8,500',
          status: 'Completed',
          specs: `${profile.roleLabel} verification completed`,
          space1Proof: normalizeImg(it.space1Image),
          space2Proof: normalizeImg(it.space2Image),
          notes: 'Verified proof record.',
        }));
      return [
        ...completedJobsList.map((cj) => ({
          ...cj,
          space1Proof: normalizeImg(cj.space1Proof) || cj.space1Proof,
          space2Proof: normalizeImg(cj.space2Proof) || cj.space2Proof,
        })),
        ...extraBoardCompleted,
      ];
    };

    const draw = () => {
      const allAgencyJobs = getAllAgencyJobs();
      const uploadedBrand = S().getUploadedBrandCreative();
      const selJob = allAgencyJobs.find((j) => j.id === activeAgencyJobId) || allAgencyJobs[0];
      autoPlaceBoardSupabaseImages();
      const getStakeholderNotifications = () => {
        const indItems = individualJobs
          .filter((ij) => ij && ij.status !== 'Completed')
          .reduce((acc, ij) => {
            const recipient = getIndividualRecipient(ij);
            const ch = ij.channel || 'WhatsApp';
            if (ij.paymentState === 'sent') {
              return acc;
            }
            if (ij.paymentState === 'paid' || ij.status === 'Payment Paid') {
              acc.push({
                id: `ind-paid-${ij.id}`,
                badge: 'Payment Paid',
                badgeTone: 'paid',
                title: `Payment Paid: ${ij.customerName}`,
                sub: `${ij.id} • ₹${ij.amount} • Paid (${recipient} via ${ch}) • Work enabled`,
                kind: 'individual-paid',
                targetId: ij.id,
              });
              return acc;
            }
            if (ij.paymentState === 'pending_notified' || ij.status === 'Payment Pending') {
              acc.push({
                id: `ind-pending-${ij.id}`,
                badge: 'Payment Pending',
                badgeTone: 'pending',
                title: `Payment Pending: ${ij.customerName}`,
                sub: `${ij.id} • ₹${ij.amount} • Sent to ${recipient} via ${ch} • Work locked`,
                kind: 'individual-pending',
                targetId: ij.id,
              });
              return acc;
            }
            acc.push({
              id: `ind-${ij.id}`,
              title: `Individual Order: ${ij.customerName}`,
              sub: `${ij.id} • ₹${ij.amount} • ${ij.status}`,
              kind: 'individual',
              targetId: ij.id,
            });
            return acc;
          }, []);
        const availItems = allAgencyJobs
          .filter((j) => !acceptedAgencyJobIds[j.id] && !completedAgencyJobIds[j.id] && !j.isStepCompleted)
          .map((j) => ({
            id: `avail-${j.id}`,
            title: `New Agency Order: ${j.campaignName}`,
            sub: `${j.jobCode} • ${j.budget}`,
            kind: 'agency-available',
            targetId: j.id,
          }));
        const doneItems = completedJobsList.slice(0, 4).map((cj) => ({
          id: `done-${cj.id}`,
          title: `Settled: ${cj.campaignName}`,
          sub: `${cj.jobCode} • ${cj.amount}`,
          kind: 'completed',
          targetId: cj.id,
        }));
        return [...indItems, ...availItems, ...doneItems];
      };
      const shNotifs = getStakeholderNotifications();
      const shUnreadCount = shNotifs.filter((n) => !readNotifIds.includes(n.id)).length;

      let mainHtml = '';

      if (activeScreen === 'dashboard') {
        const ongoingCount =
          allAgencyJobs.filter((j) => acceptedAgencyJobIds[j.id] && !completedAgencyJobIds[j.id] && !j.isStepCompleted).length +
          individualJobs.filter((ij) => ij.status !== 'Completed').length;
        mainHtml = `
          <div class="desktop-dashboard-page">
            <div class="dashboard-search-card">${global.icon('search', 20)}<input type="text" placeholder="Search jobs, campaigns or asset ID" class="dashboard-search-input-field" /></div>
            <div class="desktop-action-cards-grid">
              <div class="desktop-action-card card-blue-theme" data-nav-card="create-job">
                <div class="action-icon-box icon-blue">${global.icon('file-plus', 28)}</div>
                <div class="action-text-box"><h3>${currentRoleKey === 'proof-runner' ? 'Assigned Visits' : 'New Job'}</h3><p>${currentRoleKey === 'proof-runner' ? 'Accept visits or proof tasks nearby.' : 'Add jobs or accept from agencies.'}</p></div>
                <span class="action-card-arrow">${global.icon('arrow-right', 18)}</span>
              </div>
              <div class="desktop-action-card card-orange-theme" data-nav-card="ongoing-job">
                <div class="action-icon-box icon-orange">${global.icon('cog', 28)}</div>
                <div class="action-text-box">
                  <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
                    <h3 style="margin:0">Ongoing Job</h3>
                    ${ongoingCount > 0 ? `<span style="font-size:11px;font-weight:800;padding:2px 8px;border-radius:999px;background:#ffedd5;color:#c2410c">${ongoingCount} Active</span>` : ''}
                  </div>
                  <p>${currentRoleKey === 'proof-runner' ? 'View visits & submit proofs.' : 'Track jobs & upload proofs.'}</p>
                </div>
                <span class="action-card-arrow">${global.icon('arrow-right', 18)}</span>
              </div>
              <div class="desktop-action-card card-green-theme" data-nav-card="completed-job">
                <div class="action-icon-box icon-green">${global.icon('clipboard-check', 28)}</div>
                <div class="action-text-box"><h3>${currentRoleKey === 'proof-runner' ? 'Completed Proofs' : 'Completed Job'}</h3><p>${currentRoleKey === 'proof-runner' ? 'View verified inspection logs, audit timestamps, and settled payment receipts.' : 'View verified installation proofs and settled payment confirmations.'}</p></div>
                <span class="action-card-arrow">${global.icon('arrow-right', 18)}</span>
              </div>
            </div>
          </div>
        `;
      } else if (activeScreen === 'create-job') {
        const available = allAgencyJobs.filter((j) => !acceptedAgencyJobIds[j.id] && !completedAgencyJobIds[j.id] && !j.isStepCompleted);
        const acceptedCount = allAgencyJobs.filter((j) => acceptedAgencyJobIds[j.id] && !completedAgencyJobIds[j.id] && !j.isStepCompleted).length;
        mainHtml = `
          <div class="desktop-module-page">
            <div class="module-top-row">
              <div class="module-heading-box">
                <div class="breadcrumb-row"><button type="button" class="crumb-back-btn" data-go="dashboard">Dashboard</button><span>/</span><span class="crumb-current">${currentRoleKey === 'proof-runner' ? 'Assigned Visits' : 'New Job'}</span></div>
                <h1 class="module-main-title">${currentRoleKey === 'proof-runner' ? 'Assigned Visits' : 'New Job'}</h1>
                <p class="module-desc">${currentRoleKey === 'proof-runner' ? 'Accept verification visits nearby.' : 'Add jobs or accept from agencies.'}</p>
              </div>
            </div>
            ${currentRoleKey !== 'proof-runner'
            ? `<div class="category-pill-tabs mb-6">
                    <button type="button" class="cat-pill ${createJobTypeTab === 'agency' ? 'active' : ''}" data-cj-tab="agency">${global.icon('building-2', 16)} Agency Job</button>
                    <button type="button" class="cat-pill ${createJobTypeTab === 'individual' ? 'active' : ''}" data-cj-tab="individual">${global.icon('id-card', 16)} Individual Job</button>
                  </div>`
            : ''
          }
            ${createJobTypeTab === 'agency'
            ? `<div class="create-job-list-view">
                    ${available.length === 0
              ? `<div class="ongoing-empty-clean-box">
                            <div class="ongoing-empty-icon">${global.icon('check-circle-2', 34)}</div>
                            <h3>All Jobs Accepted!</h3>
                            <p>You have accepted all ${allAgencyJobs.length} jobs. View in Ongoing Jobs.</p>
                            <button type="button" class="btn-clean-create-submit" data-go-ongoing-agency>${global.icon('building-2', 16)} View Ongoing (${acceptedCount}) ${global.icon('arrow-right', 16)}</button>
                          </div>`
              : `<div class="desktop-jobs-grid">
                            ${available
                .map(
                  (job) => `
                              <div class="desktop-job-card">
                                <div class="card-top-header">
                                  ${job.creativeUrl
                      ? `<div class="card-brand-icon" style="padding:0;overflow:hidden;border:1px solid #e2e8f0;background:#f8fafc"><img src="${esc(job.creativeUrl)}" alt="${esc(job.brandName || job.campaignName)}" style="width:100%;height:100%;object-fit:cover;display:block" onerror="this.style.display='none'" /></div>`
                      : `<div class="card-brand-icon">${global.icon('building-2', 20)}</div>`
                    }
                                  <div class="card-title-col">
                                    <span style="font-size:10px;font-weight:700;padding:2px 8px;border-radius:4px;background:#eff6ff;color:#1d4ed8;border:1px solid #bfdbfe">${esc(profile.roleBadge)}</span>
                                    <h3>${esc(job.campaignName)}</h3>
                                    <span class="card-sub-code">${esc(job.brandName || 'Brand')} • Asset: ${esc(job.assetCode)}</span>
                                  </div>
                                </div>
                                <div style="font-size:12px;color:#334155;background:#f8fafc;border:1px solid #e2e8f0;padding:10px;border-radius:12px;margin-bottom:12px">
                                  <strong style="display:block;font-size:11px;text-transform:uppercase;margin-bottom:4px">${esc(profile.roleLabel)} Scope:</strong>
                                  <span>${esc(job.roleScope[currentRoleKey] || job.roleScope.printer)}</span>
                                </div>
                                <div class="card-meta-row">
                                  <span class="meta-pill">${global.icon('map-pin', 13)} ${esc(job.location)}</span>
                                  <span class="meta-pill due-pill">${global.icon('calendar', 13)} Due: ${esc(job.dueDate)}</span>
                                </div>
                                <div class="card-footer-row">
                                  <div class="card-amount-box"><small>Campaign Budget</small><strong>${esc(job.budget)}</strong></div>
                                  <button type="button" class="btn-accept-green" data-accept-job="${esc(job.id)}">Accept Job ${global.icon('arrow-right', 14)}</button>
                                </div>
                              </div>`
                )
                .join('')}
                          </div>`
            }
                  </div>`
            : `<div class="create-individual-direct-card">
                    <div class="direct-form-header">
                      <div class="direct-form-header-left">
                        <span class="agency-job-banner-tag individual">Individual Job Creation</span>
                        <h2>Create Individual Job</h2>
                        <p>Enter customer details and work specifications to generate order and payment link.</p>
                      </div>
                    </div>
                    <form data-ind-create-form class="individual-job-grid-clean">
                      <div class="field-clean-group"><label class="field-clean-label">Customer Name *</label><div class="field-clean-input-box"><input class="field-clean-input-inner" name="customerName" required value="${esc(indForm.customerName)}" /></div></div>
                      <div class="field-clean-group"><label class="field-clean-label">Mobile Number *</label><div class="field-clean-input-box"><input class="field-clean-input-inner" name="mobile" required value="${esc(indForm.mobile)}" /></div></div>
                      <div class="field-clean-group"><label class="field-clean-label">Mail ID *</label><div class="field-clean-input-box"><input class="field-clean-input-inner" type="email" name="email" required placeholder="customer@example.com" value="${esc(indForm.email || '')}" /></div></div>
                      <div class="field-clean-group"><label class="field-clean-label">Location *</label><div class="field-clean-input-box"><input class="field-clean-input-inner" name="location" required value="${esc(indForm.location)}" /></div></div>
                      <div class="field-clean-group"><label class="field-clean-label">Due Date *</label><div class="field-clean-input-box"><input class="field-clean-input-inner" name="dueDate" required value="${esc(indForm.dueDate)}" /></div></div>
                      <div class="field-clean-group"><label class="field-clean-label">Amount (₹) *</label><div class="field-clean-input-box"><input class="field-clean-input-inner" name="amount" required value="${esc(indForm.amount)}" /></div></div>
                      <div class="field-clean-group" style="grid-column:1/-1"><label class="field-clean-label">Work Details *</label><div class="field-clean-input-box"><input class="field-clean-input-inner" name="workDetails" required placeholder="e.g. Frontlit banner 12x8 ft" value="${esc(indForm.workDetails)}" /></div></div>
                      <input type="hidden" name="channel" value="${esc(indForm.channel || 'WhatsApp')}" data-ind-channel-input />
                      <div style="grid-column:1/-1;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:14px">
                        <div style="display:flex;align-items:center;gap:10px" role="group" aria-label="Notification Channel">
                          <button type="button" data-ind-channel="Mail" title="Send via Mail" aria-label="Mail" style="width:42px;height:42px;border-radius:10px;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;border:1.5px solid ${(indForm.channel || 'WhatsApp') === 'Mail' ? '#1d4ed8' : '#cbd5e1'};background:${(indForm.channel || 'WhatsApp') === 'Mail' ? '#eff6ff' : '#fff'};color:${(indForm.channel || 'WhatsApp') === 'Mail' ? '#1d4ed8' : '#475569'}">
                            ${global.icon('mail', 18)}
                          </button>
                          <button type="button" data-ind-channel="SMS" title="Send via SMS" aria-label="SMS" style="width:42px;height:42px;border-radius:10px;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;border:1.5px solid ${(indForm.channel || 'WhatsApp') === 'SMS' ? '#0f766e' : '#cbd5e1'};background:${(indForm.channel || 'WhatsApp') === 'SMS' ? '#f0fdfa' : '#fff'};color:${(indForm.channel || 'WhatsApp') === 'SMS' ? '#0f766e' : '#475569'}">
                            ${global.icon('message-square', 18)}
                          </button>
                          <button type="button" data-ind-channel="WhatsApp" title="Send via WhatsApp" aria-label="WhatsApp" style="width:42px;height:42px;border-radius:10px;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;border:1.5px solid ${(indForm.channel || 'WhatsApp') === 'WhatsApp' ? '#16a34a' : '#cbd5e1'};background:${(indForm.channel || 'WhatsApp') === 'WhatsApp' ? '#f0fdf4' : '#fff'};color:${(indForm.channel || 'WhatsApp') === 'WhatsApp' ? '#16a34a' : '#475569'}">
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21l1.65-3.8a9 9 0 1 1 3.4 2.9L3 21"/><path d="M9 10a.5.5 0 0 0 1 0V9a.5.5 0 0 0-1 0v1a5 5 0 0 0 5 5h1a.5.5 0 0 0 0-1h-1a.5.5 0 0 0 0 1"/></svg>
                          </button>
                        </div>
                        <button type="submit" class="btn-clean-create-submit">Submit</button>
                      </div>
                    </form>
                  </div>`
          }
          </div>
        `;
      } else if (activeScreen === 'ongoing-job') {
        const acceptedJobs = allAgencyJobs.filter((j) => acceptedAgencyJobIds[j.id] && !completedAgencyJobIds[j.id]);
        const isProofRunner = currentRoleKey === 'proof-runner';
        const qrSvg = isProofRunner ? G().generateRandomQRCodeSVG(`${selJob?.assetCode || 'CH17-02-001'}:${randomQrSeed}`) : '';
        const prFallbackImg = isProofRunner
          ? proofRunnerBillboardImage || uploadedBrand || customBillboardPhotos[selJob?.jobCode || ''] || customBillboardPhotos[activeAgencyJobId] || BILLBOARD_SVG
          : '';
        const renderSpecsTable = (rows) => `
          <div class="ongoing-specs-table" style="background:#fff;border:1px solid #e2e8f0;border-radius:12px;margin-bottom:20px;overflow:hidden">
            ${rows
            .map(
              ([label, valHtml], idx) => `
              <div style="display:grid;grid-template-columns:minmax(115px,155px) minmax(0,1fr);gap:12px;align-items:start;padding:12px 16px;${idx < rows.length - 1 ? 'border-bottom:1px solid #f1f5f9;' : ''}">
                <span style="color:#64748b;font-size:12px;font-weight:700;line-height:1.45">${esc(label)}</span>
                <div style="color:#0f172a;font-size:13px;font-weight:700;line-height:1.5;white-space:normal;word-break:break-word">${valHtml}</div>
              </div>`
            )
            .join('')}
          </div>
        `;
        const mappedJobRows = selJob
          ? [
            ['Brand', esc(selJob.brandName || '—')],
            ['Asset ID', esc(selJob.assetCode || '—')],
            ['Location', esc(selJob.location || '—')],
            ['Due Date', esc(selJob.dueDate || '—')],
            ['Payout', `<span style="color:#047857;font-weight:800">${esc(selJob.budget || '—')}</span>`],
            ['Specifications', esc(selJob.roleScope?.[currentRoleKey] || `${profile.roleLabel} verified execution`)],
          ]
          : [];
        const prDetailBody = isProofRunner
          ? `
              <div class="details-header-row" style="margin-bottom:14px">
                <button type="button" class="btn-text-back" data-ag-sub="list">${global.icon('arrow-left', 16)} Back to Ongoing Jobs</button>
                <div class="agency-job-banner-tag" style="margin:0"><span>📢</span><span>Agency Verification Visit • ${esc(selJob.jobCode)}</span></div>
              </div>
              <div style="display:flex;align-items:center;gap:8px;margin-bottom:20px;flex-wrap:wrap;background:#fff;padding:10px 14px;border-radius:12px;border:1px solid #e2e8f0">
                ${[
            ['overview', '1', 'Specs & Route'],
            ['scanner', '2', 'Scan & Capture'],
            ['review', '3', 'Review & Audit'],
            ['accepted', '4', 'Proof Accepted'],
          ]
            .map(
              ([k, n, lbl]) =>
                `<button type="button" class="pr-step-ribbon-btn" data-pr-step="${k}" style="padding:6px 12px;border-radius:8px;font-size:12px;font-weight:700;border:0;cursor:pointer;background:${proofRunnerSubStep === k ? '#059669' : '#f8fafc'};color:${proofRunnerSubStep === k ? '#fff' : '#475569'}">${n}. ${lbl}</button>`
            )
            .join('<span>→</span>')}
              </div>
              ${proofRunnerSubStep === 'overview'
            ? `<div class="ongoing-job-card-wrapper" style="max-width:56rem;margin:0 auto">
                      <div class="agency-job-banner-tag"><span>📢</span><span>Agency Verification Visit • ${esc(selJob.jobCode)}</span></div>
                      <h2 class="ongoing-campaign-name" style="white-space:normal;word-break:break-word">${esc(selJob.campaignName)}</h2>
                      ${renderSpecsTable([
              ...mappedJobRows,
              ['Distance to Site', '<span style="color:#047857">2.4 km (1.2 km away • ~6 mins)</span>'],
              ['Status', '<span class="status-badge-pending">Visit Assigned</span>'],
            ])}
                      ${renderBillboardCard(selJob.id, selJob.jobCode, selJob.campaignName, selJob.location, selJob.assetCode, false, selJob.brandName, selJob.campaignId)}
                      <div style="margin-top:20px;text-align:right">
                        <button type="button" class="btn-emerald-primary" data-pr-step="scanner">Proceed to Scan &amp; Capture ${global.icon('arrow-right', 16)}</button>
                      </div>
                    </div>`
            : proofRunnerSubStep === 'scanner'
              ? `<div>
                      ${(!proofRunnerScanImage || !proofRunnerBillboardImage) ? renderAwaitingBoardNotice(getJobCampaignId(selJob)) : ''}
                      ${aiGenNotice ? `<div style="margin-bottom:14px;padding:10px 12px;border-radius:8px;background:#ecfdf5;border:1px solid #a7f3d0;color:#065f46;font-size:12px;font-weight:600">${esc(aiGenNotice)}</div>` : ''}
                      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:24px">
                        <div style="background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:20px;display:flex;flex-direction:column;justify-content:space-between">
                          <div>
                            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
                              <strong style="font-size:14px;color:#0f172a;display:flex;align-items:center;gap:8px">${global.icon('qr-code', 18)} <span>1. Scanner interface displaying the design</span></strong>
                              <span style="font-size:11px;font-weight:700;padding:4px 10px;border-radius:999px;background:${proofRunnerIstickerScanned ? '#d1fae5;color:#065f46' : '#fef3c7;color:#92400e'}">${proofRunnerIstickerScanned ? '✓ Ready' : 'Required'}</span>
                            </div>
                            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:12px;background:#f8fafc;padding:6px;border-radius:10px;border:1px solid #e2e8f0">
                              <div style="display:flex;gap:4px">
                                ${proofRunnerScanImage
                ? `<button type="button" data-pr-view1="scan-photo" style="padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;border:0;cursor:pointer;background:${proofRunnerActiveView1 === 'scan-photo' ? '#059669' : 'transparent'};color:${proofRunnerActiveView1 === 'scan-photo' ? '#fff' : '#475569'}">📱 Scanner</button>
                                       <button type="button" data-pr-view1="qr-code" style="padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;border:0;cursor:pointer;background:${proofRunnerActiveView1 === 'qr-code' ? '#059669' : 'transparent'};color:${proofRunnerActiveView1 === 'qr-code' ? '#fff' : '#475569'}">🔲 QR</button>`
                : '<span style="font-size:11px;font-weight:700;color:#334155;padding:0 8px">iSticker QR</span>'
              }
                              </div>
                              <button type="button" data-rand-qr style="font-size:11px;font-weight:700;color:#065f46;background:#d1fae5;border:1px solid #6ee7b7;padding:4px 10px;border-radius:8px;cursor:pointer">${global.icon('refresh-cw', 12)} Randomize QR</button>
                            </div>
                            <div style="position:relative;height:256px;border-radius:12px;overflow:hidden;background:#0f172a;display:flex;align-items:center;justify-content:center;border:1px solid #e2e8f0">
                              <img src="${esc(proofRunnerActiveView1 === 'scan-photo' && proofRunnerScanImage ? proofRunnerScanImage : qrSvg)}" alt="Scanner Interface" style="width:100%;height:100%;object-fit:${proofRunnerActiveView1 === 'scan-photo' && proofRunnerScanImage ? 'cover' : 'contain'};cursor:pointer" data-zoom-img="${esc(proofRunnerActiveView1 === 'scan-photo' && proofRunnerScanImage ? proofRunnerScanImage : qrSvg)}" />
                            </div>
                          </div>
                        </div>
                        <div style="background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:20px;display:flex;flex-direction:column;justify-content:space-between">
                          <div>
                            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
                              <strong style="font-size:14px;color:#0f172a;display:flex;align-items:center;gap:8px">${global.icon('camera', 18)} <span>2. Proof runner scanning the product</span></strong>
                              <span style="font-size:11px;font-weight:700;padding:4px 10px;border-radius:999px;background:${proofRunnerBillboardCaptured ? '#d1fae5;color:#065f46' : '#fef3c7;color:#92400e'}">${proofRunnerBillboardCaptured ? '✓ Ready' : 'Required'}</span>
                            </div>
                            <div style="position:relative;height:298px;border-radius:12px;overflow:hidden;background:#0f172a;border:1px solid #e2e8f0">
                              <img src="${esc(prFallbackImg)}" alt="Mobile Billboard Capture Interface" style="width:100%;height:100%;object-fit:cover;cursor:pointer" data-zoom-img="${esc(prFallbackImg)}" />
                            </div>
                          </div>
                        </div>
                      </div>
                      <div style="margin-top:20px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap">
                        <div style="display:flex;gap:12px;flex-wrap:wrap">
                          <button type="button" class="btn-submit-issue-danger" style="padding:12px 24px" data-pr-step="report-issue">${global.icon('alert-triangle', 15)} 1. Submit an Issue</button>
                          <button type="button" class="btn-emerald-primary" style="padding:12px 24px" data-pr-step="review" ${!(proofRunnerScanImage && proofRunnerBillboardImage) ? 'disabled title="Awaiting proof images"' : ''}>${global.icon('shield-check', 16)} 2. Submit →</button>
                        </div>
                      </div>
                    </div>`
              : proofRunnerSubStep === 'report-issue'
                ? `<div style="max-width:56rem;margin:0 auto;background:#fff;border:1px solid #fecdd3;border-radius:16px;padding:24px">
                      <button type="button" class="btn-text-back" data-pr-step="scanner">${global.icon('arrow-left', 16)} Back to Camera HUD</button>
                      <h2 style="margin:12px 0">Report On-Site Defect or Issue</h2>
                      <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px">
                        ${['Torn Vinyl / Flex Banner Damage', 'Night Illumination Failure', 'Tree Obscuration', 'Structural Pole Damage', 'Missing iSticker QR']
                  .map((c) => `<button type="button" data-pr-issue="${esc(c)}" style="padding:8px 14px;border-radius:10px;font-size:12px;font-weight:700;cursor:pointer;border:1px solid;${proofRunnerIssueType === c ? 'background:#e11d48;color:#fff;border-color:#e11d48' : 'background:#f8fafc;color:#334155;border-color:#e2e8f0'}">${esc(c)}</button>`)
                  .join('')}
                      </div>
                      <textarea rows="4" data-pr-idesc style="width:100%;padding:12px;border-radius:8px;border:1px solid #cbd5e1" placeholder="Describe the issue...">${esc(proofRunnerIssueDesc)}</textarea>
                      <div style="margin-top:12px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:12px;border-radius:10px;background:#fff1f2;border:1px dashed #fda4af">
                        <div style="font-size:12px;color:#881337">
                          <strong>Attach Site Defect Photo (Supabase Storage)</strong>
                          <div style="font-size:11px;color:#9f1239">${proofRunnerIssuePhoto ? '✓ Evidence photo attached & synced' : 'Optional photo proof uploaded directly to TaaraOS bucket'}</div>
                        </div>
                        <label class="btn-outline-back" style="font-size:11.5px;padding:6px 12px;cursor:pointer;background:#fff">
                          ${global.icon('upload', 13)} <span>${proofRunnerIssuePhoto ? 'Change Photo' : 'Upload Photo'}</span>
                          <input type="file" accept="image/*" data-upload-issue-photo style="display:none" />
                        </label>
                      </div>
                      ${proofRunnerIssuePhoto ? `<img src="${esc(proofRunnerIssuePhoto)}" alt="Issue Evidence" style="margin-top:10px;max-height:160px;border-radius:10px;border:1px solid #fecdd3;display:block" />` : ''}
                      <div style="margin-top:16px;display:flex;justify-content:flex-end;gap:12px">
                        <button type="button" class="btn-outline-back" data-pr-step="scanner">Cancel</button>
                        <button type="button" class="btn-submit-issue-danger" data-pr-sub-issue>Submit Issue &amp; Move to Accepted</button>
                      </div>
                    </div>`
                : proofRunnerSubStep === 'review'
                  ? `<div style="max-width:56rem;margin:0 auto;background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:24px">
                      <button type="button" class="btn-text-back" data-pr-step="scanner">${global.icon('arrow-left', 16)} Back to Camera HUD</button>
                      <h2 style="margin:12px 0">Review Proof &amp; Telemetry • ${esc(selJob.campaignName)}</h2>
                      <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px">
                        <div style="border:1px solid #e2e8f0;border-radius:12px;padding:12px"><strong style="font-size:12px">1. Scanner interface displaying the design</strong><img src="${esc(proofRunnerScanImage || qrSvg)}" style="width:100%;height:176px;object-fit:cover;border-radius:8px;margin-top:8px" /></div>
                        <div style="border:1px solid #e2e8f0;border-radius:12px;padding:12px"><strong style="font-size:12px">2. Proof runner scanning the product</strong><img src="${esc(prFallbackImg)}" style="width:100%;height:176px;object-fit:cover;border-radius:8px;margin-top:8px" /></div>
                      </div>
                      <button type="button" class="btn-emerald-primary full-width" data-pr-final-submit>${global.icon('shield-check', 18)} Submit Proof for Instant Audit &amp; Settlement</button>
                    </div>`
                  : `<div class="proof-accepted-success-card" style="max-width:36rem;margin:0 auto">
                      <div class="accepted-checkmark-circle">${global.icon('check', 42)}</div>
                      <h2 class="accepted-title">${proofRunnerSubmissionType === 'issue' ? 'Issue Report Logged' : 'Proof Accepted'}</h2>
                      <p class="accepted-subtitle">Your field verification audit for Asset <strong>${esc(selJob.assetCode)}</strong> has been recorded live.</p>
                      <div style="background:#ecfdf5;border:1px solid #a7f3d0;border-radius:14px;padding:18px;margin:16px 0">
                        <strong class="credited-huge-text" style="color:#047857">${proofRunnerSubmissionType === 'issue' ? '₹50.00 Credited' : '₹93.20 Credited'}</strong>
                      </div>
                      <div style="display:flex;gap:12px;flex-wrap:wrap">
                        <button type="button" class="btn-outline-back" style="flex:1" data-go="completed-job">View Completed Proofs</button>
                        <button type="button" class="btn-emerald-primary" style="flex:1" data-go="wallet">Go to Wallet</button>
                      </div>
                    </div>`
          }
            `
          : `<div class="ongoing-job-card-wrapper" style="max-width:60rem;margin:0 auto">
              <div class="details-header-row" style="margin-bottom:14px">
                <button type="button" class="btn-text-back" data-ag-sub="list">${global.icon('arrow-left', 16)} Back to Ongoing Jobs</button>
                <div class="agency-job-banner-tag" style="margin:0"><span>📢</span><span>Agency Job • ${esc(selJob.jobCode)}</span></div>
              </div>
              <h2 class="ongoing-campaign-name" style="white-space:normal;word-break:break-word">${esc(selJob.campaignName)}</h2>
              ${renderSpecsTable(mappedJobRows)}
              ${renderDualProofSection(selJob.id, selJob.jobCode, selJob.budget, false, selJob)}
              ${renderBillboardCard(selJob.id, selJob.jobCode, selJob.campaignName, selJob.location, selJob.assetCode, false, selJob.brandName, selJob.campaignId)}
            </div>`;

        mainHtml = `
          <div class="desktop-module-page">
            <div class="module-top-row">
              <div class="module-heading-box">
                <div class="breadcrumb-row"><button type="button" class="crumb-back-btn" data-go="dashboard">Dashboard</button><span>/</span><span class="crumb-current">Ongoing Job</span></div>
                <h1 class="module-main-title">Ongoing Job</h1>
                <p class="module-desc">Track active jobs & submit proofs.</p>
              </div>
            </div>
            <div class="category-pill-tabs mb-6">
              <button type="button" class="cat-pill ${ongoingJobTypeTab === 'agency' ? 'active' : ''}" data-og-tab="agency">${global.icon('building-2', 16)} Agency Job</button>
              <button type="button" class="cat-pill ${ongoingJobTypeTab === 'individual' ? 'active' : ''}" data-og-tab="individual">${global.icon('id-card', 16)} Individual Job</button>
            </div>
            ${ongoingJobTypeTab === 'agency'
            ? ongoingJobSubView === 'list'
              ? acceptedJobs.length === 0
                ? `<div class="ongoing-empty-clean-box"><h3>No Ongoing Jobs</h3><p>${isProofRunner ? 'Accept visits to begin.' : 'Accept jobs to begin.'}</p><button type="button" class="btn-clean-create-submit" data-go="create-job">${isProofRunner ? 'Browse Visits' : 'Browse Jobs'}</button></div>`
                : `<div class="ongoing-job-listing-grid">
                        ${acceptedJobs
                  .map((j) => {
                    const bSigItem = getBoardDispatchedForJob(j);
                    const boardReady = Boolean(bSigItem && (bSigItem.space1Image || bSigItem.image) && (bSigItem.space2Image || bSigItem.image) && bSigItem.status !== 'completed');
                    const s1Thumb = normalizeImg(bSigItem?.space1Image || bSigItem?.image || jobCompletionProofs[j.id] || '');
                    const s2Thumb = normalizeImg(bSigItem?.space2Image || bSigItem?.image || jobInstallerProofs[j.id] || '');
                    const hasThumbSupabase = isSupabaseImage(s1Thumb) || isSupabaseImage(s2Thumb);
                    return `<div class="ongoing-agency-item-card">
                            <div>
                              <div class="ongoing-card-top" style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
                                <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
                                  ${boardReady ? `<span style="font-size:10px;font-weight:700;padding:3px 8px;border-radius:999px;background:#ecfdf5;color:#047857;border:1px solid #a7f3d0">Proof Images Ready</span>` : ''}
                                  <span class="badge-tag-status-in-progress">In Progress</span>
                                </div>
                              </div>
                              <h4 class="ongoing-card-campaign-title" style="white-space:normal;word-break:break-word;line-height:1.35">${esc(j.campaignName)}</h4>
                              ${(s1Thumb || s2Thumb)
                        ? `<div style="margin:8px 0 10px">
                                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px">
                                      <span style="font-size:10px;font-weight:700;text-transform:uppercase;color:#475569">Proof Images</span>
                                      <span style="font-size:10px;font-weight:700;color:#047857">Ready</span>
                                    </div>
                                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
                                      <div style="border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;background:#0f172a">
                                        ${s1Thumb ? `<img src="${esc(s1Thumb)}" alt="Space 1" data-zoom-img="${esc(s1Thumb)}" style="width:100%;height:78px;object-fit:cover;display:block;cursor:pointer" />` : `<div style="height:78px;display:flex;align-items:center;justify-content:center;color:#94a3b8;font-size:10px">Space 1 Pending</div>`}
                                      </div>
                                      <div style="border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;background:#0f172a">
                                        ${s2Thumb ? `<img src="${esc(s2Thumb)}" alt="Space 2" data-zoom-img="${esc(s2Thumb)}" style="width:100%;height:78px;object-fit:cover;display:block;cursor:pointer" />` : `<div style="height:78px;display:flex;align-items:center;justify-content:center;color:#94a3b8;font-size:10px">Space 2 Pending</div>`}
                                      </div>
                                    </div>
                                  </div>`
                        : ''
                      }
                              <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 12px;margin:10px 0 12px;padding:10px 12px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px">
                                <div>
                                  <span style="display:block;font-size:10px;font-weight:700;text-transform:uppercase;color:#64748b;margin-bottom:2px">Brand</span>
                                  <span style="display:block;font-size:12px;font-weight:700;color:#0f172a;white-space:normal;word-break:break-word;line-height:1.4">${esc(j.brandName || '—')}</span>
                                </div>
                                <div>
                                  <span style="display:block;font-size:10px;font-weight:700;text-transform:uppercase;color:#64748b;margin-bottom:2px">Asset ID</span>
                                  <span style="display:block;font-size:12px;font-weight:700;color:#0f172a;white-space:normal;word-break:break-word;line-height:1.4">${esc(j.assetCode || '—')}</span>
                                </div>
                                <div>
                                  <span style="display:block;font-size:10px;font-weight:700;text-transform:uppercase;color:#64748b;margin-bottom:2px">Location</span>
                                  <span style="display:block;font-size:12px;font-weight:700;color:#0f172a;white-space:normal;word-break:break-word;line-height:1.4">${esc(j.location || '—')}</span>
                                </div>
                                <div>
                                  <span style="display:block;font-size:10px;font-weight:700;text-transform:uppercase;color:#64748b;margin-bottom:2px">Due Date</span>
                                  <span style="display:block;font-size:12px;font-weight:700;color:#0f172a;white-space:normal;word-break:break-word;line-height:1.4">${esc(j.dueDate || '—')}</span>
                                </div>
                              </div>
                              <div class="ongoing-card-scope-box">
                                <strong style="display:block;font-size:11px;font-weight:700;color:#475569;margin-bottom:4px">${esc(profile.roleLabel)} Scope</strong>
                                <span style="display:block;white-space:normal;word-break:break-word;line-height:1.5;color:#1e293b">${esc(j.roleScope[currentRoleKey] || '')}</span>
                              </div>
                            </div>
                            <div class="ongoing-card-footer-strip" style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
                              <div class="ongoing-card-amount"><small>Payout</small><span>${esc(j.budget)}</span></div>
                              <button type="button" class="btn-ongoing-action" data-open-ag-details="${esc(j.id)}">Work</button>
                            </div>
                          </div>`;
                  })
                  .join('')}
                      </div>`
              : ongoingJobSubView === 'proof-accepted'
                ? `<div class="proof-accepted-success-card">
                      <div class="accepted-checkmark-circle">${global.icon('check', 42)}</div>
                      <h2 class="accepted-title">Proof Accepted</h2>
                      <p class="accepted-subtitle">Your proof has been verified & settled.</p>
                      <div class="credited-payout-box"><strong class="credited-huge-text">${esc(selJob.budget)} Credited</strong><p class="credited-sub-text">Payment credited to wallet.</p></div>
                      <div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap;margin-top:24px">
                        <button type="button" class="btn-emerald-primary" data-go="completed-job">View Completed</button>
                      </div>
                    </div>`
                : prDetailBody
            : ongoingIndSubView === 'list'
              ? `<div class="ongoing-job-listing-grid">
                    ${individualJobs
                .map((ij) => {
                  const isPaid = isIndividualJobPaid(ij);
                  const recipient = getIndividualRecipient(ij);
                  const statusStyle = isPaid
                    ? 'background:#ecfdf5;color:#047857;border:1px solid #a7f3d0'
                    : 'background:#fffbeb;color:#b45309;border:1px solid #fde68a';
                  return `<div class="ongoing-agency-item-card">
                        <div>
                          <div class="ongoing-card-top" style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
                            <span class="badge-tag-status-in-progress" style="${statusStyle}">${esc(ij.status)}</span>
                          </div>
                          <h4 class="ongoing-card-campaign-title" style="white-space:normal;word-break:break-word;line-height:1.35">${esc(ij.customerName)}</h4>
                          <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 12px;margin:10px 0 12px;padding:10px 12px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px">
                            <div>
                              <span style="display:block;font-size:10px;font-weight:700;text-transform:uppercase;color:#64748b;margin-bottom:2px">Location</span>
                              <span style="display:block;font-size:12px;font-weight:700;color:#0f172a;white-space:normal;word-break:break-word;line-height:1.4">${esc(ij.location || '—')}</span>
                            </div>
                            <div>
                              <span style="display:block;font-size:10px;font-weight:700;text-transform:uppercase;color:#64748b;margin-bottom:2px">Due Date</span>
                              <span style="display:block;font-size:12px;font-weight:700;color:#0f172a;white-space:normal;word-break:break-word;line-height:1.4">${esc(ij.dueDate || '—')}</span>
                            </div>
                            <div style="grid-column:1/-1">
                              <span style="display:block;font-size:10px;font-weight:700;text-transform:uppercase;color:#64748b;margin-bottom:2px">Sent To (${esc(ij.channel || 'WhatsApp')})</span>
                              <span style="display:block;font-size:12px;font-weight:700;color:#0f172a;white-space:normal;word-break:break-word;line-height:1.4">${esc(recipient)}</span>
                            </div>
                          </div>
                          <div class="ongoing-card-scope-box">
                            <strong style="display:block;font-size:11px;font-weight:700;color:#475569;margin-bottom:4px">Work Details</strong>
                            <span style="display:block;white-space:normal;word-break:break-word;line-height:1.5;color:#1e293b">${esc(ij.workDetails || '—')}</span>
                          </div>
                        </div>
                        <div class="ongoing-card-footer-strip" style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
                          <div class="ongoing-card-amount"><small>Amount</small><span>₹${esc(ij.amount)}</span></div>
                          ${isPaid
                      ? `<button type="button" class="btn-ongoing-action" data-open-ind="${esc(ij.id)}">Work</button>`
                      : `<button type="button" class="btn-ongoing-action" disabled aria-disabled="true" data-open-ind="${esc(ij.id)}" style="opacity:0.5;cursor:not-allowed;background:#94a3b8;color:#fff">Work</button>`
                    }
                        </div>
                      </div>`;
                })
                .join('')}
                  </div>`
              : `<div class="ongoing-job-card-wrapper" style="max-width:60rem;margin:0 auto">
                    <button type="button" class="btn-text-back" data-ind-sub="list">${global.icon('arrow-left', 16)} Back to Individual Orders</button>
                    <h2 class="ongoing-campaign-name" style="margin-top:8px;white-space:normal;word-break:break-word">${esc(activeIndividualJob.customerName)} (${esc(activeIndividualJob.id)})</h2>
                    ${renderSpecsTable([
                ['Order ID', esc(activeIndividualJob.id || '—')],
                ['Customer Name', esc(activeIndividualJob.customerName || '—')],
                ['Mobile Number', esc(activeIndividualJob.mobile || '—')],
                ['Mail ID', esc(activeIndividualJob.email || '—')],
                ['Sent To', `${esc(getIndividualRecipient(activeIndividualJob))} (${esc(activeIndividualJob.channel || 'WhatsApp')})`],
                ['Payment Status', `<span style="color:#047857;font-weight:800">${esc(activeIndividualJob.status || 'Payment Paid')}</span>`],
                ['Location', esc(activeIndividualJob.location || '—')],
                ['Due Date', esc(activeIndividualJob.dueDate || '—')],
                ['Amount', `<span style="color:#047857;font-weight:800">₹${esc(activeIndividualJob.amount || '0')}</span>`],
                ['Work Details', esc(activeIndividualJob.workDetails || '—')],
              ])}
                    ${renderBillboardCard(activeIndividualJob.id, activeIndividualJob.id, activeIndividualJob.customerName, activeIndividualJob.location, activeIndividualJob.id, true, activeIndividualJob.customerName, activeIndividualJob.id)}
                    ${renderDualProofSection(activeIndividualJob.id, activeIndividualJob.id, `₹${activeIndividualJob.amount}`, true)}
                  </div>`
          }
          </div>
        `;
      } else if (activeScreen === 'completed-job') {
        const mergedCompleted = getMergedCompletedJobs();
        const activeComp = selectedCompletedJob || mergedCompleted[0];
        mainHtml = `
          <div class="desktop-module-page">
            <div class="module-top-row">
              <div class="module-heading-box">
                <div class="breadcrumb-row"><button type="button" class="crumb-back-btn" data-go="dashboard">Dashboard</button><span>/</span><span class="crumb-current">Completed Job</span></div>
                <h1 class="module-main-title">Completed Jobs</h1>
                <p class="module-desc">Verified proofs & wallet settlements.</p>
              </div>
              ${completedJobSubView !== 'list' ? `<button type="button" class="btn-outline-back" data-comp-back>${global.icon('arrow-left', 15)} Back to Completed List</button>` : ''}
            </div>
            ${completedJobSubView === 'list'
            ? `<div class="desktop-jobs-grid">
                    ${mergedCompleted
              .map(
                (cj) => {
                  const cp1 = normalizeImg(cj.space1Proof) || RAMRAJ_PROOF_SVG;
                  const cp2 = normalizeImg(cj.space2Proof) || STORE_LAUNCH_SVG;
                  return `<div class="desktop-job-card">
                        <div class="agency-job-banner-tag ${cj.type === 'individual' ? 'individual' : ''}"><span>${cj.type === 'individual' ? '👤' : '📢'}</span><span>${cj.type === 'individual' ? 'Individual Job' : 'Agency Job'}</span></div>
                        <h3 style="margin:8px 0 4px">${esc(cj.campaignName)}</h3>
                        <span class="card-sub-code">${esc(cj.completedAt)}</span>
                        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px">
                          <img src="${esc(cp1)}" alt="Space 1 Proof" data-zoom-img="${esc(cp1)}" style="width:100%;height:78px;object-fit:cover;border-radius:8px;border:1px solid #e2e8f0;cursor:pointer;display:block" />
                          <img src="${esc(cp2)}" alt="Space 2 Proof" data-zoom-img="${esc(cp2)}" style="width:100%;height:78px;object-fit:cover;border-radius:8px;border:1px solid #e2e8f0;cursor:pointer;display:block" />
                        </div>
                        <div class="card-footer-row" style="margin-top:12px">
                          <div class="card-amount-box"><small>Settled</small><strong>${esc(cj.amount)}</strong></div>
                          <button type="button" class="btn-accept-green" data-view-comp="${esc(cj.id)}">View Proof ${global.icon('arrow-right', 14)}</button>
                        </div>
                      </div>`;
                }
              )
              .join('')}
                  </div>`
            : `<div class="view-proof-desktop-container">
                    <h2>${esc(activeComp?.campaignName || '')}</h2>
                    <div class="ongoing-specs-table" style="margin-bottom:16px">
                      <div class="spec-row"><span class="spec-label">Amount Settled</span><strong class="spec-value">${esc(activeComp?.amount || '')}</strong></div>
                    </div>
                    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px">
                      <div class="workshop-proof-frame">
                        <div style="padding:10px;background:#ecfdf5;font-size:12px;font-weight:700;color:#065f46">${esc(roleCopy.s1Title)}</div>
                        <img src="${esc(normalizeImg(activeComp?.space1Proof) || RAMRAJ_PROOF_SVG)}" class="workshop-img" style="height:224px;object-fit:cover;cursor:pointer" data-zoom-img="${esc(normalizeImg(activeComp?.space1Proof) || RAMRAJ_PROOF_SVG)}" />
                      </div>
                      <div class="workshop-proof-frame">
                        <div style="padding:10px;background:#eff6ff;font-size:12px;font-weight:700;color:#1e40af">${esc(roleCopy.s2Title)}</div>
                        <img src="${esc(normalizeImg(activeComp?.space2Proof) || STORE_LAUNCH_SVG)}" class="workshop-img" style="height:224px;object-fit:cover;cursor:pointer" data-zoom-img="${esc(normalizeImg(activeComp?.space2Proof) || STORE_LAUNCH_SVG)}" />
                      </div>
                    </div>
                  </div>`
          }
          </div>
        `;
      } else if (activeScreen === 'interconnect') {
        const mx = interconnectMatrix || { modules: [], campaigns: [], recentEvents: [], openIssues: [] };
        const mods = Array.isArray(mx.modules) ? mx.modules : [];
        const camps = Array.isArray(mx.campaigns) ? mx.campaigns : [];
        const evts = Array.isArray(mx.recentEvents) ? mx.recentEvents : [];
        mainHtml = `
          <div class="desktop-module-page">
            <div class="module-top-row">
              <div class="module-heading-box">
                <div class="breadcrumb-row"><button type="button" class="crumb-back-btn" data-go="dashboard">Dashboard</button><span>/</span><span class="crumb-current">Supabase Module Interconnect</span></div>
                <h1 class="module-main-title">Cross-Module Supabase Interconnect</h1>
                <p class="module-desc">Live shared state connecting Fabricator, Printer, Logistics, Installer, Proof Runner, Main Agency App &amp; Board Site on ${esc(mx.host || dbStatus.host || 'merscfrtbbufafegohcl.supabase.co')}.</p>
              </div>
              <button type="button" class="btn-blue-primary" data-refresh-interconnect>${global.icon('refresh-cw', 14)} Refresh Live Matrix</button>
            </div>
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-bottom:20px">
              ${mods.map((m) => {
                const isSelf = m.role === currentRoleKey;
                return `<a href="/portal/${esc(m.role)}" style="text-decoration:none;background:#fff;border:1.5px solid ${isSelf ? '#2563eb' : '#e2e8f0'};border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:6px;color:#0f172a">
                  <div style="display:flex;justify-content:space-between;align-items:center">
                    <span style="font-size:10px;font-weight:800;color:#1d4ed8;background:#eff6ff;padding:2px 8px;border-radius:999px">STEP ${m.step}</span>
                    ${isSelf ? '<span style="font-size:10px;font-weight:800;color:#047857">ACTIVE PORTAL</span>' : ''}
                  </div>
                  <strong style="font-size:14px">${esc(m.label)}</strong>
                  <span style="font-size:11px;color:#64748b">${esc(m.businessName || m.processLabel)}</span>
                  <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:4px;font-size:10.5px;font-weight:700">
                    <span style="padding:2px 7px;border-radius:999px;background:#ecfdf5;color:#047857">${Number(m.completed || 0)} Done</span>
                    <span style="padding:2px 7px;border-radius:999px;background:#fffbeb;color:#b45309">${Number(m.active || 0)} Active</span>
                    <span style="padding:2px 7px;border-radius:999px;background:#f1f5f9;color:#475569">${Number(m.pending || 0)} Queue</span>
                  </div>
                </a>`;
              }).join('') || '<div style="padding:16px;background:#fff;border:1px solid #e2e8f0;border-radius:12px;font-size:12.5px;color:#64748b">Loading module summary from Supabase...</div>'}
            </div>
            <div class="desktop-form-card" style="padding:18px;margin-bottom:20px">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;gap:10px;flex-wrap:wrap">
                <h3 style="margin:0;font-size:15px">Campaign × 5-Module Live Pipeline Matrix (${camps.length})</h3>
                <span style="font-size:11px;color:#64748b">Click any module pill to jump directly to that role's job workspace</span>
              </div>
              <div style="display:flex;flex-direction:column;gap:10px">
                ${camps.slice(0, 15).map((c) => `
                  <div style="border:1px solid #e2e8f0;border-radius:12px;padding:12px 14px;background:#f8fafc">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px">
                      <div>
                        <strong style="font-size:13px;color:#0f172a">${esc(c.campaignName)}</strong>
                        <span style="font-size:11px;color:#64748b;margin-left:8px">${esc(c.jobCode)} • ${esc(c.brandName || c.location)}</span>
                      </div>
                      <span style="font-size:11px;font-weight:800;padding:3px 9px;border-radius:999px;background:${c.progress >= 100 ? '#dcfce7;color:#15803d' : '#dbeafe;color:#1d4ed8'}">${Number(c.progress || 0)}% • ${esc(c.status)}</span>
                    </div>
                    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:6px">
                      ${(c.steps || []).map((st) => {
                        const isDone = st.status === 'completed';
                        const isReady = st.status === 'dispatched' || st.status === 'ready_for_work' || st.status === 'uploaded';
                        const bg = isDone ? '#ecfdf5;border-color:#6ee7b7;color:#065f46' : isReady ? '#fffbeb;border-color:#fcd34d;color:#92400e' : '#fff;border-color:#e2e8f0;color:#475569';
                        return `<a href="/portal/${esc(st.role)}?campaignId=${encodeURIComponent(c.campaignId)}&openJob=1" style="text-decoration:none;border:1px solid;border-radius:8px;padding:6px 8px;font-size:11px;font-weight:700;display:flex;justify-content:space-between;align-items:center;background:${bg}">
                          <span>${st.step}. ${esc(st.label)}</span>
                          <span>${isDone ? '✓' : isReady ? '●' : '○'}</span>
                        </a>`;
                      }).join('')}
                    </div>
                  </div>
                `).join('') || '<div style="font-size:12.5px;color:#64748b">No campaigns found in Supabase yet.</div>'}
              </div>
            </div>
            <div class="desktop-form-card" style="padding:18px">
              <h3 style="margin:0 0 12px;font-size:15px">Live Cross-Module Activity Feed (Supabase Events)</h3>
              <div style="display:flex;flex-direction:column;gap:8px">
                ${evts.slice(0, 15).map((ev) => `
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;padding:8px 12px;border-radius:9px;background:#f8fafc;border:1px solid #e2e8f0;font-size:12px">
                    <div>
                      <strong style="color:#0f172a">${esc(ev.eventType || 'EVENT')}</strong>
                      <span style="color:#64748b;margin-left:6px">${esc(ev.role || 'system')}${ev.campaignId ? ` • ${esc(ev.campaignId)}` : ''}${ev.jobCode ? ` • ${esc(ev.jobCode)}` : ''}</span>
                    </div>
                    <span style="font-size:11px;color:#64748b;white-space:nowrap">${esc(ev.createdAt ? new Date(ev.createdAt).toLocaleString('en-IN') : '')}</span>
                  </div>
                `).join('') || '<div style="font-size:12.5px;color:#64748b">No recent Supabase events yet.</div>'}
              </div>
            </div>
          </div>
        `;
      } else if (activeScreen === 'wallet') {
        const balNum = Number(profile.walletBalance || 0);
        const balStr = `₹${balNum.toLocaleString('en-IN', { minimumFractionDigits: currentRoleKey === 'proof-runner' ? 2 : 0, maximumFractionDigits: 2 })}`;
        mainHtml = `
          <div class="desktop-module-page">
            <div class="module-top-row"><div class="module-heading-box"><h1 class="module-main-title">Wallet</h1><p class="module-desc">Manage your payouts, withdrawals, and Supabase settlement ledger.</p></div></div>
            <div class="desktop-wallet-grid">
              <div class="wallet-mint-balance-card">
                <div class="balance-head-row"><span>Available Balance</span><div class="wallet-badge-circle">${global.icon('building', 20)}</div></div>
                <strong class="balance-mega-text">${balStr}</strong>
                <p class="balance-settle-note">Synced with Supabase (${esc(dbStatus.bucket || 'TaaraOS')}) • Instant UPI / Net Banking settlement.</p>
              </div>
              <div class="wallet-withdraw-card">
                <h3>Withdraw</h3>
                <div class="withdraw-input-box"><span class="currency-symbol">₹</span><input type="number" min="1" step="any" value="8500" /></div>
                <button type="button" class="btn-blue-primary full-width" data-withdraw-btn>Withdraw</button>
              </div>
            </div>
            <div class="desktop-form-card" style="margin-top:20px;padding:20px">
              <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px">
                <h3 style="margin:0;font-size:15px">Supabase Transaction Ledger</h3>
                <span style="font-size:11px;font-weight:700;color:#0369a1;background:#f0f9ff;border:1px solid #bae6fd;padding:3px 9px;border-radius:999px">${walletTransactions.length} Recorded</span>
              </div>
              ${walletTransactions.length === 0
                ? '<div style="font-size:12.5px;color:#64748b;padding:12px 0">No payouts or withdrawals recorded yet. Completing a job or withdrawing will save directly to Supabase.</div>'
                : `<div style="display:flex;flex-direction:column;gap:8px">
                    ${walletTransactions.slice(0, 15).map((tx) => {
                      const isDebit = tx.type === 'withdrawal';
                      return `<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 12px;border-radius:10px;border:1px solid #e2e8f0;background:#f8fafc">
                        <div>
                          <strong style="display:block;font-size:12.5px;color:#0f172a">${esc(tx.note || (isDebit ? 'Withdrawal Request' : 'Job Settlement Credit'))}</strong>
                          <span style="font-size:11px;color:#64748b">${esc(tx.jobCode ? `${tx.jobCode} • ` : '')}${esc(tx.createdAt ? new Date(tx.createdAt).toLocaleString('en-IN') : '')}</span>
                        </div>
                        <strong style="font-size:13px;color:${isDebit ? '#b91c1c' : '#047857'}">${isDebit ? '-' : '+'}₹${Number(tx.amount || 0).toLocaleString('en-IN')}</strong>
                      </div>`;
                    }).join('')}
                  </div>`
              }
            </div>
          </div>
        `;
      } else if (activeScreen === 'signup') {
        mainHtml = `
          <div class="desktop-module-page">
            <div class="module-top-row">
              <div class="module-heading-box">
                <h1 class="module-main-title">${esc(profile.roleLabel)} Sign Up</h1>
                <p class="module-desc">Register your ${esc(profile.roleLabel)} workspace.</p>
              </div>
              <button type="button" class="btn-outline-back" data-go="dashboard">${global.icon('arrow-left', 15)} Back to Dashboard</button>
            </div>
            <form class="desktop-form-card" style="max-width:42rem;padding:24px" data-sh-signup-form>
              <div class="form-grid-2">
                <div class="form-field"><label>Business Name</label><input type="text" name="businessName" value="${esc(profile.businessName)}" required /></div>
                <div class="form-field"><label>NIZAM ID</label><input type="text" name="nizamId" value="${esc(profile.nizamId)}" required /></div>
              </div>
              <div class="form-grid-2">
                <div class="form-field"><label>Mobile</label><input type="text" name="mobile" value="${esc(profile.mobile)}" required /></div>
                <div class="form-field"><label>Email</label><input type="email" name="email" value="${esc(profile.email)}" required /></div>
              </div>
              <div class="form-grid-2">
                <div class="form-field"><label>Address</label><input type="text" name="address" value="${esc(profile.address)}" required /></div>
                <div class="form-field"><label>Pincode</label><input type="text" name="pincode" value="${esc(profile.pincode)}" required /></div>
              </div>
              <div class="form-submit-row" style="margin-top:16px;display:flex;gap:12px">
                <button type="submit" class="btn-blue-primary">Save & Enter</button>
                <button type="button" class="btn-outline-back" data-go="signin">Already registered? Sign In</button>
              </div>
            </form>
          </div>
        `;
      } else if (activeScreen === 'signin') {
        mainHtml = `
          <div class="desktop-module-page">
            <div class="module-top-row">
              <div class="module-heading-box">
                <h1 class="module-main-title">${esc(profile.roleLabel)} Sign In</h1>
                <p class="module-desc">Sign in with NIZAM ID or mobile.</p>
              </div>
              <button type="button" class="btn-outline-back" data-go="dashboard">${global.icon('arrow-left', 15)} Back to Dashboard</button>
            </div>
            <form class="desktop-form-card" style="max-width:34rem;padding:24px" data-sh-signin-form>
              <div class="form-field"><label>NIZAM ID or Registered Mobile</label><input type="text" name="nizamId" value="${esc(profile.nizamId)}" required /></div>
              <div class="form-field" style="margin-top:12px"><label>Passcode / OTP</label><input type="password" name="passcode" value="123456" required /></div>
              <div class="form-submit-row" style="margin-top:16px;display:flex;gap:10px;flex-wrap:wrap">
                <button type="submit" class="btn-blue-primary">Sign In</button>
              </div>
            </form>
          </div>
        `;
      } else if (activeScreen === 'account') {
        mainHtml = `
          <div class="desktop-module-page">
            <div class="module-top-row"><div class="module-heading-box"><h1 class="module-main-title">Account</h1><p class="module-desc">Profile, NIZAM registration credentials, and business identity.</p></div></div>
            <div class="desktop-account-details-card" style="max-width:44rem">
              <div class="account-detail-item">${global.icon('building-2', 20)}<div><strong>${esc(profile.businessName)}</strong><span>${esc(profile.roleLabel)}</span></div></div>
              <div class="account-detail-item">${global.icon('receipt', 20)}<div class="nizam-row-flex"><div><strong>${esc(profile.nizamId)}</strong><span>NIZAM Partner Identifier</span></div><button type="button" class="btn-copy-tag" data-copy-nizam="${esc(profile.nizamId)}">${global.icon('copy', 15)} Copy</button></div></div>
              <div class="account-detail-item">${global.icon('phone', 20)}<div><strong>${esc(profile.mobile)}</strong><span>Registered Contact</span></div></div>
              <div class="account-detail-item">${global.icon('mail', 20)}<div><strong>${esc(profile.email)}</strong><span>Email</span></div></div>
              <div class="account-detail-item">${global.icon('map-pin', 20)}<div><strong>${esc(profile.address)}, PIN ${esc(profile.pincode)}</strong><span>Address</span></div></div>
              <div class="account-actions-footer-bar" style="display:flex;gap:10px;flex-wrap:wrap">
                <button type="button" class="btn-blue-primary" data-go="signup">${global.icon('edit-3', 15)} Edit Profile</button>
                <button type="button" class="btn-outline-back" data-go="dashboard">Back to Dashboard</button>
                <button type="button" class="btn-outline-back" style="color:#b91c1c;border-color:#fecaca" data-sh-signout>${global.icon('log-out', 15)} Sign Out</button>
              </div>
            </div>
          </div>
        `;
      }

      root.innerHTML = `
        <div class="desktop-stakeholder-app">
          <header class="desktop-app-header">
            <div class="header-inner-container">
              <div class="header-left-col">
                <a href="/roles" class="header-brand-wrap"><span class="brand-logo-text">TAARAA</span><sup class="brand-tm">™</sup></a>
              </div>
              <div class="header-right-col">
                <nav class="header-nav-tabs" style="overflow:visible">
                  <div data-sh-notif-wrap style="position:relative;display:inline-flex;align-items:center">
                    <button type="button" class="header-nav-icon-btn ${notifOpen ? 'active' : ''}" data-sh-notif-btn aria-label="Notifications" title="Notifications" style="position:relative">
                      ${global.icon('bell', 16)}
                      ${shUnreadCount > 0 ? `<span data-sh-notif-count style="min-width:16px;height:16px;padding:0 4px;border-radius:999px;background:#ef4444;color:#fff;font-size:10px;font-weight:800;line-height:16px;text-align:center">${shUnreadCount}</span>` : ''}
                    </button>
                    ${notifOpen
          ? `<div data-sh-notif-panel style="position:absolute;top:calc(100% + 8px);right:0;width:340px;max-width:90vw;max-height:400px;overflow-y:auto;background:#fff;color:#0f172a;border:1px solid #e2e8f0;border-radius:14px;box-shadow:0 16px 40px rgba(15,23,42,.18);z-index:90">
                            <div style="display:flex;align-items:center;justify-content:space-between;padding:12px 14px;border-bottom:1px solid #f1f5f9">
                              <div style="display:flex;align-items:center;gap:8px">
                                <strong style="font-size:13px;color:#0f172a">Notifications</strong>
                                ${shUnreadCount > 0 ? `<span style="font-size:10px;font-weight:800;padding:2px 7px;border-radius:999px;background:#eff6ff;color:#1d4ed8">${shUnreadCount} New</span>` : ''}
                              </div>
                              ${shNotifs.length > 0 ? `<button type="button" data-sh-notif-mark-read style="font-size:11px;font-weight:700;color:#1d4ed8;background:none;border:0;cursor:pointer">Mark all read</button>` : ''}
                            </div>
                            ${shNotifs.length === 0
            ? '<div style="padding:24px 16px;text-align:center;font-size:12px;color:#64748b">No notifications yet.</div>'
            : `<div style="display:flex;flex-direction:column">
                                    ${shNotifs
              .map((n) => {
                const isRead = readNotifIds.includes(n.id);
                const badgeStyle =
                  n.badgeTone === 'paid'
                    ? 'background:#ecfdf5;color:#047857;border:1px solid #a7f3d0'
                    : 'background:#fffbeb;color:#b45309;border:1px solid #fde68a';
                return `<button type="button" data-sh-notif-item="${esc(n.id)}" data-notif-kind="${esc(n.kind)}" data-notif-target="${esc(n.targetId)}" style="text-align:left;width:100%;padding:11px 14px;border:0;border-bottom:1px solid #f8fafc;background:${isRead ? '#fff' : '#eff6ff'};cursor:pointer;display:flex;align-items:flex-start;justify-content:space-between;gap:10px">
                                          <div>
                                            ${n.badge ? `<span style="display:inline-block;font-size:10px;font-weight:800;padding:2px 7px;border-radius:999px;margin-bottom:4px;${badgeStyle}">${esc(n.badge)}</span>` : ''}
                                            <strong style="display:block;font-size:12px;color:#0f172a;margin-bottom:2px">${esc(n.title)}</strong>
                                            <span style="display:block;font-size:11px;color:#64748b">${esc(n.sub)}</span>
                                          </div>
                                          ${!isRead ? '<span style="width:8px;height:8px;border-radius:50%;background:#2563eb;flex-shrink:0;margin-top:4px"></span>' : ''}
                                        </button>`;
              })
              .join('')}
                                  </div>`
          }
                          </div>`
          : ''
        }
                  </div>
                  <button type="button" class="header-nav-icon-btn ${activeScreen === 'dashboard' ? 'active' : ''}" data-go="dashboard">${global.icon('home', 16)} Home</button>
                  <button type="button" class="header-nav-icon-btn ${activeScreen === 'wallet' ? 'active' : ''}" data-go="wallet">${global.icon('wallet', 16)} Wallet</button>
                  <button type="button" class="header-nav-icon-btn ${activeScreen === 'account' ? 'active' : ''}" data-go="account">${global.icon('user', 16)} Profile</button>
                </nav>
                <div data-sh-screens></div>
              </div>
            </div>
          </header>
          <main class="desktop-main-canvas">
            <div class="desktop-content-wrapper">${mainHtml}</div>
          </main>
          ${popUpBar
          ? `<div style="position:fixed;bottom:24px;right:24px;z-index:60;background:#0f172a;color:#fff;padding:16px 20px;border-radius:14px;box-shadow:0 12px 32px rgba(0,0,0,.3);max-width:400px;border:1px solid #334155">
                  <div style="font-size:11px;font-weight:800;color:#34d399">${esc(popUpBar.badge || 'UPDATED')} • ${esc(popUpBar.code || '')}</div>
                  <strong style="display:block;font-size:14px;margin:4px 0">${esc(popUpBar.title)}</strong>
                  <p style="font-size:12px;color:#cbd5e1;margin:0 0 10px">${esc(popUpBar.message)}</p>
                  ${popUpBar.actionText ? `<button type="button" class="btn-primary btn-sm" style="background:#059669" data-popup-act>${esc(popUpBar.actionText)}</button>` : ''}
                </div>`
          : ''
        }
        </div>
      `;
      global.refreshIcons(root);
      UI().mountAllScreensMenu(root.querySelector('[data-sh-screens]'));

      // Bind interactions
      root.querySelector('[data-sh-notif-btn]')?.addEventListener('click', (e) => {
        e.stopPropagation();
        notifOpen = !notifOpen;
        draw();
      });
      root.querySelector('[data-sh-notif-mark-read]')?.addEventListener('click', (e) => {
        e.stopPropagation();
        saveReadNotifs(Array.from(new Set([...readNotifIds, ...shNotifs.map((n) => n.id)])));
        draw();
      });
      root.querySelectorAll('[data-sh-notif-item]').forEach((item) =>
        item.addEventListener('click', (e) => {
          e.stopPropagation();
          const nid = item.getAttribute('data-sh-notif-item');
          const kind = item.getAttribute('data-notif-kind');
          const tid = item.getAttribute('data-notif-target');
          if (nid && !readNotifIds.includes(nid)) {
            saveReadNotifs([...readNotifIds, nid]);
          }
          notifOpen = false;
          if (kind === 'individual' || kind === 'individual-paid' || kind === 'individual-pending') {
            const targetInd = individualJobs.find((x) => x.id === tid) || individualJobs[0];
            activeScreen = 'ongoing-job';
            ongoingJobTypeTab = 'individual';
            if (isIndividualJobPaid(targetInd)) {
              activeIndividualJob = targetInd;
              ongoingIndSubView = 'details';
              restoreActiveJobPhotos();
            } else {
              ongoingIndSubView = 'list';
            }
          } else if (kind === 'agency-available') {
            activeScreen = 'create-job';
            createJobTypeTab = 'agency';
          } else if (kind === 'completed') {
            selectedCompletedJob = completedJobsList.find((x) => x.id === tid) || completedJobsList[0];
            activeScreen = 'completed-job';
            completedJobSubView = selectedCompletedJob?.type === 'individual' ? 'view-proof-individual' : 'view-proof-agency';
          }
          draw();
        })
      );
      root.querySelectorAll('[data-sh-signout]').forEach((b) =>
        b.addEventListener('click', async () => {
          try {
            const raw = localStorage.getItem('taaraa_stakeholder_session');
            const sess = raw ? JSON.parse(raw) : {};
            await fetch('/api/auth/signout', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ email: sess.email || profile.email || '', role: currentRoleKey }),
            }).catch(() => {});
            localStorage.removeItem('taaraa_stakeholder_session');
          } catch {}
          window.location.href = '/signin';
        })
      );
      root.querySelector('[data-sh-force-sync]')?.addEventListener('click', async (e) => {
        const btn = e.currentTarget;
        btn.disabled = true;
        btn.textContent = 'Syncing...';
        syncStakeholderStateToDB();
        await S().syncAllToSupabase();
        dbStatus = await S().checkDbHealth();
        triggerPopUp({ badge: 'SUPABASE', title: 'Supabase Sync Complete', message: `Synced ${profile.roleLabel} profile, jobs, proofs, and wallet to ${dbStatus.host || 'Supabase'}.` });
      });
      root.querySelectorAll('[data-go]').forEach((b) =>
        b.addEventListener('click', () => {
          notifOpen = false;
          activeScreen = b.getAttribute('data-go');
          if (activeScreen === 'completed-job') completedJobSubView = 'list';
          if (activeScreen === 'interconnect' && S().fetchInterconnectMatrix) {
            S().fetchInterconnectMatrix(25).then((mx) => {
              if (mx) {
                interconnectMatrix = mx;
                draw();
              }
            });
          }
          draw();
        })
      );
      root.querySelector('[data-refresh-interconnect]')?.addEventListener('click', async (e) => {
        const btn = e.currentTarget;
        btn.disabled = true;
        btn.textContent = 'Refreshing...';
        const mx = S().fetchInterconnectMatrix ? await S().fetchInterconnectMatrix(25) : null;
        if (mx) interconnectMatrix = mx;
        draw();
      });
      root.querySelectorAll('[data-handoff-next]').forEach((b) =>
        b.addEventListener('click', async () => {
          const cid = b.getAttribute('data-handoff-next');
          const toRole = b.getAttribute('data-handoff-to');
          if (!cid || !toRole || !S().dispatchModuleHandoffInSupabase) return;
          b.disabled = true;
          b.textContent = 'Handing off...';
          const res = await S().dispatchModuleHandoffInSupabase({
            campaignId: cid,
            fromRole: currentRoleKey,
            toRole,
            handedOffBy: profile.businessName,
            space1Image: activeCompletionProofPhoto || '',
            space2Image: activeInstallerProofPhoto || '',
          });
          if (res?.success) {
            triggerPopUp({
              badge: 'MODULE HANDOFF',
              title: `Handed Off to ${toRole.toUpperCase()}`,
              code: cid,
              message: `Supabase signal and proofs dispatched from ${profile.roleLabel} to ${toRole}.`,
              actionText: `Open ${toRole} →`,
              onAction: () => {
                window.location.href = `/portal/${toRole}?campaignId=${encodeURIComponent(cid)}&openJob=1`;
              },
            });
          } else {
            triggerPopUp({
              badge: 'HANDOFF NOTICE',
              title: 'Supabase Write Required',
              message: res?.error || 'Update SUPABASE_SECRET_KEY in .env/Vercel to persist cross-module handoffs.',
            });
          }
          draw();
        })
      );
      root.querySelectorAll('[data-nav-card]').forEach((c) =>
        c.addEventListener('click', () => {
          notifOpen = false;
          activeScreen = c.getAttribute('data-nav-card');
          if (activeScreen === 'create-job' && S().syncFromDbNow) {
            S().syncFromDbNow({ force: true }).then(() => {
              syncBoardAcceptedJobs();
              draw();
            });
          } else if (activeScreen === 'ongoing-job') {
            ongoingJobTypeTab = 'agency';
            ongoingJobSubView = 'list';
            ongoingIndSubView = 'list';
            refreshSupabaseImagesForActiveJob(false);
          }
          draw();
        })
      );
      root.querySelectorAll('[data-copy-nizam]').forEach((b) =>
        b.addEventListener('click', () => {
          navigator.clipboard?.writeText(b.getAttribute('data-copy-nizam'));
          alert('NIZAM ID copied to clipboard!');
        })
      );
      root.querySelector('[data-toggle-visits]')?.addEventListener('click', () => {
        availableForVisits = !availableForVisits;
        syncStakeholderStateToDB();
        draw();
      });
      root.querySelectorAll('[data-cj-tab]').forEach((b) =>
        b.addEventListener('click', () => {
          createJobTypeTab = b.getAttribute('data-cj-tab');
          draw();
        })
      );
      root.querySelectorAll('[data-og-tab]').forEach((b) =>
        b.addEventListener('click', () => {
          ongoingJobTypeTab = b.getAttribute('data-og-tab');
          draw();
        })
      );
      root.querySelectorAll('[data-go-ongoing-agency]').forEach((b) =>
        b.addEventListener('click', () => {
          activeScreen = 'ongoing-job';
          ongoingJobTypeTab = 'agency';
          ongoingJobSubView = 'list';
          draw();
        })
      );
      root.querySelectorAll('[data-accept-job]').forEach((b) =>
        b.addEventListener('click', () => {
          const id = b.getAttribute('data-accept-job');
          const job = allAgencyJobs.find((j) => j.id === id);
          if (!job) return;
          const campId = getJobCampaignId(job);
          const approvePayload = {
            campaignId: campId,
            role: currentRoleKey,
            jobId: id,
            jobCode: job.jobCode,
            campaignName: job.campaignName,
            brandName: job.brandName,
            agencyName: job.agencyName,
            approvedBy: profile.businessName || profile.roleLabel,
          };
          if (currentRoleKey === 'proof-runner') {
            acceptedAgencyJobIds[id] = true;
            activeAgencyJobId = id;
            restoreActiveJobPhotos();
            syncStakeholderStateToDB();
            if (campId && S().approveJobInSupabase) S().approveJobInSupabase(approvePayload);
            proofRunnerSubStep = 'overview';
            ongoingJobTypeTab = 'agency';
            ongoingJobSubView = 'details';
            activeScreen = 'ongoing-job';
            draw();
          } else {
            acceptedAgencyJobIds[id] = true;
            activeAgencyJobId = id;
            syncStakeholderStateToDB();
            if (campId && S().approveJobInSupabase) S().approveJobInSupabase(approvePayload);
            S().recordWorkflowEventInDb({ eventType: 'AGENCY_JOB_APPROVED', role: currentRoleKey, campaignId: campId, jobCode: job.jobCode, details: { campaignName: job.campaignName, brandName: job.brandName, approvedBy: profile.businessName } });
            triggerPopUp({
              title: `${job.campaignName} Accepted!`,
              code: job.jobCode,
              badge: profile.roleBadge,
              message: 'Job accepted • Moved to Ongoing Jobs.',
              actionText: 'View in Ongoing Jobs →',
              onAction: () => {
                activeScreen = 'ongoing-job';
                ongoingJobTypeTab = 'agency';
                ongoingJobSubView = 'details';
                draw();
              },
            });
          }
        })
      );
      root.querySelectorAll('[data-ind-channel]').forEach((btn) =>
        btn.addEventListener('click', () => {
          const ch = btn.getAttribute('data-ind-channel') || 'WhatsApp';
          indForm.channel = ch;
          const hiddenInp = root.querySelector('[data-ind-channel-input]');
          if (hiddenInp) hiddenInp.value = ch;
          const styles = {
            Mail: { b: '#1d4ed8', bg: '#eff6ff', fg: '#1d4ed8' },
            SMS: { b: '#0f766e', bg: '#f0fdfa', fg: '#0f766e' },
            WhatsApp: { b: '#16a34a', bg: '#f0fdf4', fg: '#16a34a' },
          };
          root.querySelectorAll('[data-ind-channel]').forEach((b) => {
            const k = b.getAttribute('data-ind-channel');
            const active = k === ch;
            const st = styles[k] || styles.WhatsApp;
            b.style.borderColor = active ? st.b : '#cbd5e1';
            b.style.background = active ? st.bg : '#fff';
            b.style.color = active ? st.fg : '#475569';
          });
        })
      );
      root.querySelector('[data-ind-create-form]')?.addEventListener('submit', (e) => {
        e.preventDefault();
        const v = Object.fromEntries(new FormData(e.target).entries());
        const chosenChannel = String(v.channel || indForm.channel || 'WhatsApp');
        const recipient =
          chosenChannel === 'Mail'
            ? String(v.email || v.mobile || '').trim()
            : String(v.mobile || v.email || '').trim();
        const nowMs = Date.now();
        const newInd = {
          id: `IND-${roleMeta.prefix}-${Math.floor(1000 + Math.random() * 9000)}`,
          customerName: v.customerName,
          mobile: v.mobile,
          email: v.email || '',
          location: v.location,
          workDetails: v.workDetails,
          dueDate: v.dueDate,
          amount: v.amount,
          channel: chosenChannel,
          sentTo: recipient,
          status: 'Payment Pending',
          paymentState: 'sent',
          step: 'pending',
          createdAtMs: nowMs,
          pendingNotifyAt: nowMs + 5000,
          paidAt: nowMs + 15000,
          createdAt: 'Just now',
        };
        individualJobs = [newInd, ...individualJobs];
        activeIndividualJob = newInd;
        syncStakeholderStateToDB();
        S().recordWorkflowEventInDb({
          eventType: 'INDIVIDUAL_JOB_CREATED',
          role: currentRoleKey,
          jobCode: newInd.id,
          details: {
            customerName: newInd.customerName,
            mobile: newInd.mobile,
            email: newInd.email,
            sentTo: recipient,
            channel: chosenChannel,
            amount: newInd.amount,
          },
        });
        ongoingJobTypeTab = 'individual';
        ongoingIndSubView = 'list';
        activeScreen = 'dashboard';
        notifOpen = false;
        triggerPopUp({
          badge: `SENT VIA ${chosenChannel.toUpperCase()}`,
          title: `Order Sent to ${recipient}`,
          code: newInd.id,
          message: `Individual job for ${newInd.customerName} (₹${newInd.amount}) sent to ${recipient} via ${chosenChannel}. Work will unlock once payment is paid.`,
          actionText: 'Open Ongoing Jobs →',
          onAction: () => {
            popUpBar = null;
            activeScreen = 'ongoing-job';
            ongoingJobTypeTab = 'individual';
            ongoingIndSubView = 'list';
            draw();
          },
        });
      });
      root.querySelectorAll('[data-open-ag-details]').forEach((b) =>
        b.addEventListener('click', () => {
          activeAgencyJobId = b.getAttribute('data-open-ag-details');
          ongoingJobSubView = 'details';
          if (currentRoleKey === 'proof-runner') proofRunnerSubStep = 'overview';
          restoreActiveJobPhotos();
          autoPlaceBoardSupabaseImages();
          draw();
          if (!isSupabaseImage(activeCompletionProofPhoto) || !isSupabaseImage(activeInstallerProofPhoto)) {
            refreshSupabaseImagesForActiveJob(false);
          }
        })
      );
      root.querySelectorAll('[data-sync-supabase]').forEach((b) =>
        b.addEventListener('click', () => {
          b.textContent = 'Refreshing...';
          b.disabled = true;
          refreshSupabaseImagesForActiveJob(true);
        })
      );
      root.querySelectorAll('[data-ag-sub]').forEach((b) =>
        b.addEventListener('click', () => {
          ongoingJobSubView = b.getAttribute('data-ag-sub');
          draw();
        })
      );
      root.querySelectorAll('[data-open-ind]').forEach((b) =>
        b.addEventListener('click', () => {
          const target = individualJobs.find((x) => x.id === b.getAttribute('data-open-ind'));
          if (!target || !isIndividualJobPaid(target)) return;
          activeIndividualJob = target;
          ongoingIndSubView = 'details';
          restoreActiveJobPhotos();
          autoPlaceBoardSupabaseImages();
          draw();
        })
      );
      root.querySelectorAll('[data-ind-sub]').forEach((b) =>
        b.addEventListener('click', () => {
          ongoingIndSubView = b.getAttribute('data-ind-sub');
          draw();
        })
      );
      root.querySelectorAll('[data-rm-space]').forEach((b) =>
        b.addEventListener('click', () => {
          const sl = Number(b.getAttribute('data-rm-space'));
          const isInd = b.getAttribute('data-is-ind') === '1';
          if (isInd) {
            const indId = activeIndividualJob?.id || 'IND-DEFAULT';
            if (sl === 1) {
              indCompletionProofPhoto = null;
              delete indCompletionProofs[indId];
            } else {
              indInstallerProofPhoto = null;
              delete indInstallerProofs[indId];
            }
          } else {
            if (sl === 1) {
              activeCompletionProofPhoto = null;
              delete jobCompletionProofs[activeAgencyJobId];
            } else {
              activeInstallerProofPhoto = null;
              delete jobInstallerProofs[activeAgencyJobId];
            }
          }
          syncStakeholderStateToDB();
          draw();
        })
      );
      root.querySelectorAll('[data-submit-both]').forEach((b) =>
        b.addEventListener('click', () => {
          if (b.getAttribute('data-submit-both') === 'ind') handleSubmitIndCompletion(activeIndividualJob);
          else handleSubmitAgencyCompletion(selJob);
        })
      );

      // Proof Runner bindings
      root.querySelectorAll('[data-pr-step]').forEach((b) =>
        b.addEventListener('click', () => {
          proofRunnerSubStep = b.getAttribute('data-pr-step');
          draw();
        })
      );
      root.querySelector('[data-rand-qr]')?.addEventListener('click', () => {
        randomQrSeed = Math.floor(100000 + Math.random() * 899999);
        proofRunnerActiveView1 = 'qr-code';
        draw();
      });
      root.querySelectorAll('[data-pr-view1]').forEach((b) =>
        b.addEventListener('click', () => {
          proofRunnerActiveView1 = b.getAttribute('data-pr-view1');
          draw();
        })
      );
      root.querySelectorAll('[data-pr-issue]').forEach((b) =>
        b.addEventListener('click', () => {
          proofRunnerIssueType = b.getAttribute('data-pr-issue');
          draw();
        })
      );
      root.querySelector('[data-pr-idesc]')?.addEventListener('input', (e) => {
        proofRunnerIssueDesc = e.target.value;
      });
      root.querySelectorAll('[data-upload-proof-slot]').forEach((inp) =>
        inp.addEventListener('change', (e) => {
          const file = e.target.files?.[0];
          if (!file) return;
          const sl = Number(inp.getAttribute('data-upload-proof-slot') || 1);
          const isInd = inp.getAttribute('data-is-ind') === '1';
          const reader = new FileReader();
          uploadingSlotKey = `${isInd ? 'ind' : 'ag'}-${sl}`;
          draw();
          reader.onload = async () => {
            const dataUrl = String(reader.result || '');
            const jobCode = isInd ? (activeIndividualJob?.id || 'IND') : (selJob?.jobCode || activeAgencyJobId);
            const cid = isInd ? (activeIndividualJob?.id || 'IND') : (getJobCampaignId(selJob) || activeAgencyJobId);
            const up = await S().uploadToSupabase(dataUrl, {
              folder: `taaraa_os/stakeholders/${cid}/${currentRoleKey}`,
              fileName: `${currentRoleKey}_slot${sl}_${Date.now()}.jpg`,
            });
            const finalUrl = up?.url || dataUrl;
            uploadingSlotKey = null;
            if (isInd) {
              const indId = activeIndividualJob?.id || 'IND-DEFAULT';
              if (sl === 1) {
                indCompletionProofPhoto = finalUrl;
                indCompletionProofs[indId] = finalUrl;
              } else {
                indInstallerProofPhoto = finalUrl;
                indInstallerProofs[indId] = finalUrl;
              }
            } else {
              if (sl === 1) {
                activeCompletionProofPhoto = finalUrl;
                jobCompletionProofs[activeAgencyJobId] = finalUrl;
                if (currentRoleKey === 'proof-runner') {
                  proofRunnerScanImage = finalUrl;
                  proofRunnerIstickerScanned = true;
                  proofRunnerActiveView1 = 'scan-photo';
                }
              } else {
                activeInstallerProofPhoto = finalUrl;
                jobInstallerProofs[activeAgencyJobId] = finalUrl;
                if (currentRoleKey === 'proof-runner') {
                  proofRunnerBillboardImage = finalUrl;
                  proofRunnerBillboardCaptured = true;
                }
              }
              if (S().updateStakeholderLiveSlot) {
                S().updateStakeholderLiveSlot(currentRoleKey, sl, finalUrl, `Uploaded by ${profile.businessName}`);
              }
            }
            S().recordProofInDb({
              role: currentRoleKey,
              slot: sl,
              imageUrl: finalUrl,
              jobCode,
              campaignId: isInd ? '' : cid,
              isSupabase: Boolean(up?.isSupabase),
              note: `Direct upload to Supabase (${up?.isSupabase ? 'TaaraOS' : 'fallback'})`,
            });
            syncStakeholderStateToDB();
            aiGenNotice = up?.isSupabase
              ? `Space ${sl} proof uploaded to Supabase Storage (${dbStatus.bucket || 'TaaraOS'}).`
              : `Space ${sl} proof saved (${up?.supabaseError || 'local fallback — check SUPABASE_SECRET_KEY'}).`;
            draw();
          };
          reader.readAsDataURL(file);
        })
      );
      root.querySelector('[data-upload-issue-photo]')?.addEventListener('change', (e) => {
        const file = e.target.files?.[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = async () => {
          const dataUrl = String(reader.result || '');
          const up = await S().uploadToSupabase(dataUrl, {
            folder: `taaraa_os/issues/${currentRoleKey}`,
            fileName: `issue_${Date.now()}.jpg`,
          });
          proofRunnerIssuePhoto = up?.url || dataUrl;
          draw();
        };
        reader.readAsDataURL(file);
      });
      root.querySelector('[data-pr-sub-issue]')?.addEventListener('click', () => {
        proofRunnerSubmissionType = 'issue';
        profile.walletBalance = Math.round((Number(profile.walletBalance || 0) + 50) * 100) / 100;
        const issueDoc = {
          id: `iss_${Date.now()}`,
          role: currentRoleKey,
          campaignId: selJob?.campaignId || '',
          jobCode: selJob?.jobCode || '',
          assetCode: selJob?.assetCode || '',
          issueType: proofRunnerIssueType,
          description: proofRunnerIssueDesc || '',
          photoUrl: proofRunnerIssuePhoto || '',
          payoutAmount: 50,
          reportedBy: profile.businessName,
          status: 'Reported',
          createdAt: new Date().toISOString(),
        };
        issueReports = [issueDoc, ...issueReports].slice(0, 100);
        const issueTx = {
          id: `txn_${Date.now()}`,
          role: currentRoleKey,
          type: 'credit',
          amount: 50,
          balanceAfter: profile.walletBalance,
          jobCode: selJob?.jobCode || '',
          note: `Issue report bonus: ${proofRunnerIssueType}`,
          status: 'Completed',
          createdAt: new Date().toISOString(),
        };
        walletTransactions = [issueTx, ...walletTransactions].slice(0, 100);
        saveProfile();
        if (S().recordIssueReportInDb) S().recordIssueReportInDb(issueDoc);
        if (S().recordWalletTransactionInDb) S().recordWalletTransactionInDb(issueTx);
        proofRunnerIssueDesc = '';
        proofRunnerIssuePhoto = null;
        proofRunnerSubStep = 'accepted';
        draw();
      });
      root.querySelector('[data-pr-final-submit]')?.addEventListener('click', () => {
        if (!selJob) return;
        proofRunnerSubmissionType = 'proof';
        const s1 = proofRunnerScanImage || '';
        const s2 = proofRunnerBillboardImage || '';
        if (s1) jobCompletionProofs[selJob.id] = s1;
        if (s2) jobInstallerProofs[selJob.id] = s2;
        profile.walletBalance = Math.round((Number(profile.walletBalance || 0) + 93.2) * 100) / 100;
        const prTx = {
          id: `txn_${Date.now()}`,
          role: 'proof-runner',
          type: 'credit',
          amount: 93.2,
          balanceAfter: profile.walletBalance,
          jobCode: selJob.jobCode,
          note: `ProofRunner audit settlement: ${selJob.campaignName}`,
          status: 'Completed',
          createdAt: new Date().toISOString(),
        };
        walletTransactions = [prTx, ...walletTransactions].slice(0, 100);
        saveProfile();
        if (S().recordWalletTransactionInDb) S().recordWalletTransactionInDb(prTx);

        if (s1 && s2) {
          const now = new Date();
          const timeStr = now.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) + ' • ' + now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
          completedJobsList = [
            {
              id: selJob.id,
              type: 'agency',
              jobCode: selJob.jobCode,
              assetCode: selJob.assetCode,
              campaignName: selJob.campaignName,
              brandName: selJob.brandName || 'RAMRAJ',
              location: selJob.location,
              completedAt: timeStr,
              amount: '₹93.20',
              status: 'Completed',
              specs: selJob.roleScope?.['proof-runner'] || 'Mobile QR Scanner & Completed Billboard Verification',
              space1Proof: s1,
              space2Proof: s2,
              assignedParty: profile.businessName,
              notes: `ProofRunner™ (${profile.businessName}) submitted verified audit for ${selJob.campaignName}.`,
            },
            ...completedJobsList.filter((c) => c.id !== selJob.id),
          ];
          S().safeSetStorage(`taaraa_completed_jobs_${currentRoleKey}`, completedJobsList);
          completedAgencyJobIds[selJob.id] = true;
          S().safeSetStorage(`taaraa_completed_agency_job_ids_${currentRoleKey}`, completedAgencyJobIds);
          syncStakeholderStateToDB();
          S().recordStakeholderCompletion('proof-runner', {
            proofPhoto: s1,
            secondPhoto: s2,
            jobCode: selJob.jobCode,
          });
          if (S().completeModuleStepInSupabase) {
            S().completeModuleStepInSupabase({
              campaignId: getJobCampaignId(selJob),
              role: 'proof-runner',
              jobCode: selJob.jobCode,
              campaignName: selJob.campaignName,
              brandName: selJob.brandName,
              location: selJob.location,
              space1Image: s1,
              space2Image: s2,
              completedBy: profile.businessName,
              completedAt: timeStr,
              payoutAmount: 93.2,
              balanceAfter: profile.walletBalance,
            });
          }
          if (S().markBoardProcessCompleted) {
            S().markBoardProcessCompleted(getJobCampaignId(selJob), 'proof-runner', {
              jobCode: selJob.jobCode,
              campaignName: selJob.campaignName,
              brandName: selJob.brandName,
              space1Image: s1,
              space2Image: s2,
              completedBy: profile.businessName,
              completedAt: timeStr,
            });
          }
        }
        S().recordWorkflowEventInDb({
          eventType: 'PROOF_RUNNER_AUDIT_SUBMITTED',
          role: 'proof-runner',
          jobCode: selJob.jobCode,
          campaignId: selJob.campaignId,
          details: { assetId: selJob.assetCode, payoutAmount: 93.2 },
        });
        proofRunnerSubStep = 'accepted';
        draw();
      });

      // Completed jobs & lightboxes
      root.querySelectorAll('[data-view-comp]').forEach((b) =>
        b.addEventListener('click', () => {
          const mergedCompleted = getMergedCompletedJobs();
          const targetId = b.getAttribute('data-view-comp');
          selectedCompletedJob = mergedCompleted.find((x) => x.id === targetId) || mergedCompleted[0];
          activeScreen = 'completed-job';
          completedJobSubView = selectedCompletedJob?.type === 'individual' ? 'view-proof-individual' : 'view-proof-agency';
          draw();
        })
      );
      root.querySelector('[data-comp-back]')?.addEventListener('click', () => {
        completedJobSubView = 'list';
        draw();
      });
      root.querySelector('[data-withdraw-btn]')?.addEventListener('click', () => {
        const inp = root.querySelector('.withdraw-input-box input');
        const amt = Math.max(0, Number(inp?.value || 0));
        if (amt <= 0) {
          alert('Enter a valid withdrawal amount.');
          return;
        }
        if (Number(profile.walletBalance || 0) < amt) {
          alert('Insufficient wallet balance for this withdrawal.');
          return;
        }
        profile.walletBalance = Math.round((Number(profile.walletBalance || 0) - amt) * 100) / 100;
        const wTx = {
          id: `txn_${Date.now()}`,
          role: currentRoleKey,
          type: 'withdrawal',
          amount: amt,
          balanceAfter: profile.walletBalance,
          jobCode: '',
          note: `Wallet withdrawal by ${profile.businessName}`,
          status: 'Completed',
          createdAt: new Date().toISOString(),
        };
        walletTransactions = [wTx, ...walletTransactions].slice(0, 100);
        syncStakeholderStateToDB();
        if (S().recordWalletTransactionInDb) S().recordWalletTransactionInDb(wTx);
        S().recordWorkflowEventInDb({ eventType: 'STAKEHOLDER_WITHDRAWAL_REQUESTED', role: currentRoleKey, details: { amount: amt, balanceAfter: profile.walletBalance } });
        draw();
        triggerPopUp({ badge: 'WITHDRAWAL RECORDED', title: `₹${amt.toLocaleString('en-IN')} Withdrawal Initiated`, message: 'Transaction saved to your Supabase wallet ledger.' });
      });
      root.querySelectorAll('[data-zoom-img]').forEach((el) =>
        el.addEventListener('click', () => UI().showLightbox(el.getAttribute('data-zoom-img'), 'High Resolution Proof Inspection'))
      );
      root.querySelector('[data-popup-act]')?.addEventListener('click', () => {
        if (popUpBar?.onAction) popUpBar.onAction();
      });
      root.querySelector('[data-sh-signup-form]')?.addEventListener('submit', (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        profile.businessName = String(fd.get('businessName') || profile.businessName);
        profile.nizamId = String(fd.get('nizamId') || profile.nizamId);
        profile.mobile = String(fd.get('mobile') || profile.mobile);
        profile.email = String(fd.get('email') || profile.email);
        profile.address = String(fd.get('address') || profile.address);
        profile.pincode = String(fd.get('pincode') || profile.pincode);
        saveProfile();
        activeScreen = 'dashboard';
        draw();
      });
      root.querySelector('[data-sh-signin-form]')?.addEventListener('submit', (e) => {
        e.preventDefault();
        activeScreen = 'dashboard';
        draw();
      });
    };

    window.addEventListener('taaraa_db_hydrated', () => {
      profile = loadProfile(currentRoleKey);
      completedJobsList = getInitialCompletedJobs(currentRoleKey);
      try {
        const s = localStorage.getItem(`taaraa_completed_agency_job_ids_${currentRoleKey}`);
        if (s) completedAgencyJobIds = JSON.parse(s);
        const aRaw = localStorage.getItem(`taaraa_accepted_agency_job_ids_${currentRoleKey}`);
        if (aRaw) acceptedAgencyJobIds = JSON.parse(aRaw);
        const indRaw = localStorage.getItem(`taaraa_individual_jobs_${currentRoleKey}`);
        if (indRaw) {
          const parsedInd = JSON.parse(indRaw);
          if (Array.isArray(parsedInd) && parsedInd.length) individualJobs = parsedInd;
        }
        const bpRaw = localStorage.getItem(`taaraa_custom_billboard_photos_${currentRoleKey}`);
        if (bpRaw) customBillboardPhotos = JSON.parse(bpRaw);
        const bsRaw = localStorage.getItem(`taaraa_custom_billboard_specs_${currentRoleKey}`);
        if (bsRaw) customBillboardSpecs = JSON.parse(bsRaw);
        const jcpRaw = localStorage.getItem(`taaraa_job_completion_proofs_${currentRoleKey}`);
        if (jcpRaw) jobCompletionProofs = JSON.parse(jcpRaw);
        const jipRaw = localStorage.getItem(`taaraa_job_installer_proofs_${currentRoleKey}`);
        if (jipRaw) jobInstallerProofs = JSON.parse(jipRaw);
        const icpRaw = localStorage.getItem(`taaraa_ind_completion_proofs_${currentRoleKey}`);
        if (icpRaw) indCompletionProofs = JSON.parse(icpRaw);
        const iipRaw = localStorage.getItem(`taaraa_ind_installer_proofs_${currentRoleKey}`);
        if (iipRaw) indInstallerProofs = JSON.parse(iipRaw);
        const sigRaw = localStorage.getItem(`taaraa_board_signal_${currentRoleKey}`);
        if (sigRaw) incomingBoardSignal = JSON.parse(sigRaw);
        const rnRaw = localStorage.getItem(`taaraa_sh_read_notifs_${currentRoleKey}`);
        if (rnRaw) readNotifIds = JSON.parse(rnRaw);
        const visRaw = localStorage.getItem(`taaraa_sh_visits_${currentRoleKey}`);
        if (visRaw !== null) availableForVisits = Boolean(JSON.parse(visRaw));
        const wtxRaw = localStorage.getItem(`taaraa_wallet_txs_${currentRoleKey}`);
        if (wtxRaw) {
          const parsedTx = JSON.parse(wtxRaw);
          if (Array.isArray(parsedTx)) walletTransactions = parsedTx;
        }
        const issRaw = localStorage.getItem(`taaraa_issue_reports_${currentRoleKey}`);
        if (issRaw) {
          const parsedIss = JSON.parse(issRaw);
          if (Array.isArray(parsedIss)) issueReports = parsedIss;
        }
      } catch { }
      syncBoardAcceptedJobs();
      restoreActiveJobPhotos();
      autoPlaceBoardSupabaseImages();
      draw();
      reconcileIndividualPaymentTimers();
    });
    window.addEventListener('taaraa:db-status', (e) => {
      if (e?.detail) {
        dbStatus = e.detail;
        draw();
      }
    });
    window.addEventListener('taaraa_interconnect_updated', (e) => {
      if (e?.detail) {
        interconnectMatrix = e.detail;
        if (activeScreen === 'interconnect' || activeScreen === 'ongoing-job') draw();
      }
    });
    if (S().fetchInterconnectMatrix) {
      S().fetchInterconnectMatrix(20).then((mx) => {
        if (mx) interconnectMatrix = mx;
      });
    }
    window.addEventListener('taaraa_pipeline_sync_event', () => {
      syncBoardAcceptedJobs();
      restoreActiveJobPhotos();
      autoPlaceBoardSupabaseImages();
      draw();
      reconcileIndividualPaymentTimers();
    });
    window.addEventListener('taaraa_board_workflow_update', () => {
      syncBoardAcceptedJobs();
      autoPlaceBoardSupabaseImages();
      draw();
    });
    window.addEventListener('taaraa_supabase_updated', () => {
      syncBoardAcceptedJobs();
      autoPlaceBoardSupabaseImages();
      draw();
    });
    window.addEventListener('taaraa_board_signal', (e) => {
      const det = e?.detail;
      if (det && det.role === currentRoleKey) {
        incomingBoardSignal = det.payload || null;
        syncBoardAcceptedJobs();
        autoPlaceBoardSupabaseImages();
        draw();
      }
    });
    window.addEventListener('storage', (e) => {
      if (
        e.key === `taaraa_board_signal_${currentRoleKey}` ||
        e.key === 'taaraa_board_signals' ||
        e.key === 'taaraa_board_workflow_v1' ||
        e.key === 'taaraa_supabase_proofs_map_v1' ||
        e.key === 'taaraa_supabase_bucket_index_v1' ||
        e.key === 'taaraa_board_proofs_map_v1' ||
        e.key === 'taaraa-demo-v2'
      ) {
        try {
          const sigRaw = localStorage.getItem(`taaraa_board_signal_${currentRoleKey}`);
          incomingBoardSignal = sigRaw ? JSON.parse(sigRaw) : null;
        } catch { }
        syncBoardAcceptedJobs();
        autoPlaceBoardSupabaseImages();
        draw();
      }
    });
    document.addEventListener('click', (e) => {
      if (!notifOpen) return;
      const wrap = root.querySelector('[data-sh-notif-wrap]');
      if (wrap && !wrap.contains(e.target)) {
        notifOpen = false;
        draw();
      }
    });
    const reconcileIndividualPaymentTimers = () => {
      const hasTimed = individualJobs.some((ij) => ij && ij.paidAt && ij.paymentState !== 'paid' && ij.status !== 'Completed');
      if (!hasTimed) return;

      const now = Date.now();
      let changed = false;
      let newlyPaidJob = null;
      let newlyPendingJob = null;

      individualJobs = individualJobs.map((ij) => {
        if (!ij || ij.status === 'Completed') return ij;
        if (ij.paidAt && now >= ij.paidAt && ij.paymentState !== 'paid') {
          changed = true;
          const updated = {
            ...ij,
            paymentState: 'paid',
            status: 'Payment Paid',
            step: 'confirmed',
            paidTimeStr: new Date(now).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          };
          newlyPaidJob = updated;
          return updated;
        }
        if (ij.pendingNotifyAt && now >= ij.pendingNotifyAt && ij.paymentState === 'sent') {
          changed = true;
          const updated = {
            ...ij,
            paymentState: 'pending_notified',
            status: 'Payment Pending',
            step: 'pending',
          };
          newlyPendingJob = updated;
          return updated;
        }
        return ij;
      });

      if (changed) {
        if (activeIndividualJob) {
          activeIndividualJob = individualJobs.find((x) => x.id === activeIndividualJob.id) || activeIndividualJob;
        }
        syncStakeholderStateToDB();
        if (newlyPaidJob) {
          S().recordWorkflowEventInDb({
            eventType: 'INDIVIDUAL_PAYMENT_PAID',
            role: currentRoleKey,
            jobCode: newlyPaidJob.id,
            details: {
              customerName: newlyPaidJob.customerName,
              sentTo: getIndividualRecipient(newlyPaidJob),
              channel: newlyPaidJob.channel,
              amount: newlyPaidJob.amount,
            },
          });
          const paidRef = newlyPaidJob;
          triggerPopUp({
            badge: 'PAYMENT PAID',
            title: 'Payment Paid • Work Unlocked!',
            code: paidRef.id,
            message: `₹${paidRef.amount} paid by ${paidRef.customerName} (${getIndividualRecipient(paidRef)}). You can now start work.`,
            actionText: 'Start Work →',
            onAction: () => {
              popUpBar = null;
              activeIndividualJob = individualJobs.find((x) => x.id === paidRef.id) || paidRef;
              activeScreen = 'ongoing-job';
              ongoingJobTypeTab = 'individual';
              ongoingIndSubView = 'details';
              restoreActiveJobPhotos();
              draw();
            },
          });
        } else if (newlyPendingJob) {
          const pendRef = newlyPendingJob;
          triggerPopUp({
            badge: 'PAYMENT PENDING',
            title: 'Payment Pending',
            code: pendRef.id,
            message: `Payment of ₹${pendRef.amount} for ${pendRef.customerName} (${getIndividualRecipient(pendRef)}) is pending. Work unlocks once paid.`,
            actionText: 'View Ongoing Jobs →',
            onAction: () => {
              popUpBar = null;
              activeScreen = 'ongoing-job';
              ongoingJobTypeTab = 'individual';
              ongoingIndSubView = 'list';
              draw();
            },
          });
        }
        return;
      }
    };

    const onLiveSupabaseUpdate = () => {
      syncBoardAcceptedJobs();
      autoPlaceBoardSupabaseImages();
      draw();
    };
    window.addEventListener('taaraa_demo_update', onLiveSupabaseUpdate);
    window.addEventListener('taaraa_db_hydrated', onLiveSupabaseUpdate);
    window.addEventListener('taaraa_board_workflow_update', onLiveSupabaseUpdate);
    window.addEventListener('taaraa_models_updated', onLiveSupabaseUpdate);
    draw();
    reconcileIndividualPaymentTimers();
    setInterval(reconcileIndividualPaymentTimers, 5000);
  }

  document.addEventListener('DOMContentLoaded', initStakeholderPortal);
})(window);
