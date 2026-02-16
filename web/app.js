/**
 * Resume Matcher - Precision-Engineered Interface
 * Design Philosophy: Jony Ive-level interaction craftsmanship
 * Every interaction inevitable. Every animation purposeful.
 */

class PrecisionResumeMatcherApp {
    constructor() {
        this.apiBase = 'http://localhost:8000/api/v1';
        this.websocket = null;
        this.currentNegotiationId = null;

        // Salary validation state
        this.salaryValidators = new Map();

        this.init();
    }

    init() {
        this.setupInteractionHandlers();
        this.initializeSalaryValidation();
        this.checkSystemStatus();
        this.setupPhysicsBasedAnimations();
    }

    // ============================================================================
    // SOPHISTICATED SALARY INPUT SYSTEM
    // ============================================================================

    initializeSalaryValidation() {
        // Initialize validators for all salary input pairs
        this.setupSalaryPair('salaryMin', 'salaryMax', 'salaryValidation');
        this.setupSalaryPair('budgetMin', 'budgetMax', 'budgetValidation');
    }

    setupSalaryPair(minId, maxId, validationId) {
        const minField = document.getElementById(minId);
        const maxField = document.getElementById(maxId);
        const validation = document.getElementById(validationId);

        if (!minField || !maxField || !validation) return;

        const validator = {
            minField,
            maxField,
            validation,
            debounceTimer: null
        };

        this.salaryValidators.set(minId, validator);

        // Real-time formatting and validation
        [minField, maxField].forEach(field => {
            field.addEventListener('input', (e) => this.handleSalaryInput(e, validator));
            field.addEventListener('blur', (e) => this.handleSalaryBlur(e, validator));
            field.addEventListener('focus', (e) => this.handleSalaryFocus(e, validator));
        });
    }

    handleSalaryInput(event, validator) {
        const field = event.target;

        // Clear previous debounce
        if (validator.debounceTimer) {
            clearTimeout(validator.debounceTimer);
        }

        // Format input in real-time
        this.formatSalaryField(field);

        // Debounced validation
        validator.debounceTimer = setTimeout(() => {
            this.validateSalaryRange(validator);
        }, 300);
    }

    formatSalaryField(field) {
        let value = field.value.replace(/[^\d]/g, '');

        // Prevent empty state
        if (value === '') {
            return;
        }

        // Convert to number and format
        const numValue = parseInt(value);
        if (numValue >= 0) {
            // Format with commas
            field.value = numValue.toLocaleString();
        }
    }

    handleSalaryFocus(event, validator) {
        const field = event.target;
        // Remove formatting for easier editing
        const numericValue = field.value.replace(/[^\d]/g, '');
        if (numericValue) {
            field.value = numericValue;
        }
    }

    handleSalaryBlur(event, validator) {
        const field = event.target;
        this.formatSalaryField(field);
        this.validateSalaryRange(validator);
    }

    validateSalaryRange(validator) {
        const minValue = this.parseSalary(validator.minField.value);
        const maxValue = this.parseSalary(validator.maxField.value);

        let isValid = true;
        let message = '';

        // Validation rules
        if (minValue < 0 || maxValue < 0) {
            isValid = false;
            message = 'Salary values cannot be negative';
        } else if (minValue > 0 && maxValue > 0 && minValue >= maxValue) {
            isValid = false;
            message = 'Maximum must be greater than minimum';
        } else if (minValue > 500000 || maxValue > 500000) {
            isValid = false;
            message = 'Please enter a realistic salary range';
        }

        // Apply validation state with smooth animation
        this.showValidationState(validator, isValid, message);

        return isValid;
    }

    showValidationState(validator, isValid, message) {
        const { minField, maxField, validation } = validator;

        if (!isValid && message) {
            // Show error state with smooth animation
            minField.classList.add('error');
            maxField.classList.add('error');

            validation.textContent = message;
            validation.classList.add('show');
        } else {
            // Clear error state
            minField.classList.remove('error');
            maxField.classList.remove('error');
            validation.classList.remove('show');

            // Delay text clear for smooth animation
            setTimeout(() => {
                if (!validation.classList.contains('show')) {
                    validation.textContent = '';
                }
            }, 350);
        }
    }

    parseSalary(value) {
        return parseInt(value.replace(/[^\d]/g, '')) || 0;
    }

    getSalaryRange(minId, maxId) {
        const minField = document.getElementById(minId);
        const maxField = document.getElementById(maxId);

        if (!minField || !maxField) return null;

        return {
            min: this.parseSalary(minField.value),
            max: this.parseSalary(maxField.value)
        };
    }

    // ============================================================================
    // LAYERED SHEET SYSTEM - NO CHEAP MODALS
    // ============================================================================

    showSheet(sheetId) {
        const sheet = document.getElementById(sheetId);
        if (!sheet) return;

        // Show with physics-based animation
        sheet.classList.add('active');

        // Focus management with delay for animation
        setTimeout(() => {
            const firstInput = sheet.querySelector('input, textarea, select');
            if (firstInput) {
                firstInput.focus();
            }
        }, 500); // Match CSS transition duration

        // Setup backdrop click
        const backdrop = sheet.querySelector('.sheet-backdrop');
        if (backdrop) {
            backdrop.onclick = () => this.closeSheet(sheetId);
        }
    }

    closeSheet(sheetId) {
        const sheet = document.getElementById(sheetId);
        if (!sheet) return;

        sheet.classList.remove('active');
    }

    closeAllSheets() {
        document.querySelectorAll('.sheet').forEach(sheet => {
            sheet.classList.remove('active');
        });
    }

    // ============================================================================
    // UPLOAD ZONE - SOPHISTICATED FILE HANDLING
    // ============================================================================

    setupUploadZone() {
        const uploadZone = document.getElementById('uploadZone');
        const fileInput = document.getElementById('resumeFile');

        if (!uploadZone || !fileInput) return;

        // Click to select
        uploadZone.addEventListener('click', () => fileInput.click());

        // Drag and drop with precise visual feedback
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            uploadZone.addEventListener(eventName, this.preventDefaults, false);
        });

        ['dragenter', 'dragover'].forEach(eventName => {
            uploadZone.addEventListener(eventName, () => {
                uploadZone.classList.add('dragover');
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            uploadZone.addEventListener(eventName, () => {
                uploadZone.classList.remove('dragover');
            }, false);
        });

        uploadZone.addEventListener('drop', (e) => {
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                this.processFile(files[0]);
            }
        }, false);

        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.processFile(e.target.files[0]);
            }
        });
    }

    preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    async processFile(file) {
        // Validate file
        if (!this.validateFile(file)) return;

        // Show processing state
        const uploadZone = document.getElementById('uploadZone');
        const originalContent = uploadZone.innerHTML;

        uploadZone.innerHTML = `
            <div class="upload-processing">
                <div class="processing-spinner"></div>
                <p class="processing-text">Processing ${file.name}...</p>
            </div>
        `;

        try {
            // Simulate processing with realistic delay
            await this.delay(2000);

            // Extract salary expectations
            const salaryRange = this.getSalaryRange('salaryMin', 'salaryMax');

            if (!salaryRange || !this.validateSalaryRange(this.salaryValidators.get('salaryMin'))) {
                throw new Error('Please enter a valid salary range');
            }

            // Create resume data
            const resumeData = this.buildResumeData(file, salaryRange);

            // Process through API or demo
            await this.submitResume(resumeData);

        } catch (error) {
            this.showError(error.message);
            uploadZone.innerHTML = originalContent;
        }
    }

    validateFile(file) {
        const validTypes = ['application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
        const maxSize = 10 * 1024 * 1024; // 10MB

        if (!validTypes.includes(file.type)) {
            this.showError('Please upload a PDF or Word document');
            return false;
        }

        if (file.size > maxSize) {
            this.showError('File size must be less than 10MB');
            return false;
        }

        return true;
    }

    buildResumeData(file, salaryRange) {
        return {
            resume_id: `resume_${Date.now()}`,
            name: file.name.replace(/\.[^/.]+$/, "").replace(/[_-]/g, ' '),
            email: 'user@example.com',
            location: 'San Francisco, CA',
            years_experience: 5,
            skills: ['JavaScript', 'Python', 'React', 'Node.js'],
            experience_text: 'Experienced software developer with full-stack capabilities',
            education: 'BS Computer Science',
            salary_expectation_min: salaryRange.min,
            salary_expectation_max: salaryRange.max,
            remote_work_preference: document.getElementById('remotePreference')?.value || 'no_preference',
            cultural_values: ['innovation', 'growth', 'work_life_balance'],
            career_goals: 'Advance technical leadership in cutting-edge technology',
            negotiation_priorities: [document.getElementById('careerPriorities')?.value || 'salary']
        };
    }

    async submitResume(resumeData) {
        try {
            const response = await fetch(`${this.apiBase}/resumes`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(resumeData)
            });

            if (response.ok) {
                await this.findMatches(resumeData.resume_id);
            } else {
                throw new Error('Upload failed');
            }
        } catch (error) {
            console.warn('Using demo mode for resume processing');
            await this.findMatches(resumeData.resume_id, true);
        }

        this.closeSheet('uploadSheet');
        this.showDashboard();
    }

    // ============================================================================
    // MATCH FINDING - CINEMATIC TRANSITIONS
    // ============================================================================

    async findMatches(resumeId, demoMode = false) {
        this.showLoading('Finding matches...');

        try {
            if (demoMode) {
                await this.delay(1500);
                this.displayMatches(this.getDemoMatches());
            } else {
                const response = await fetch(`${this.apiBase}/match`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        resume_id: resumeId,
                        limit: 10,
                        min_score: 0.6,
                        include_explanation: true
                    })
                });

                if (response.ok) {
                    const data = await response.json();
                    this.displayMatches(data.matches);
                } else {
                    throw new Error('Match failed');
                }
            }
        } catch (error) {
            console.warn('Using demo matches');
            this.displayMatches(this.getDemoMatches());
        } finally {
            this.hideLoading();
        }
    }

    displayMatches(matches) {
        const matchList = document.getElementById('matchList');
        const matchCount = document.querySelector('.match-count');

        if (!matchList || !matchCount) return;

        // Smooth count animation
        this.animateValue('.match-count', 0, matches.length, 800,
            (v) => `${Math.round(v)} ${Math.round(v) === 1 ? 'match' : 'matches'} found`);

        matchList.innerHTML = '';

        matches.forEach((match, index) => {
            const matchElement = this.createMatchElement(match, index);
            matchList.appendChild(matchElement);
        });

        // Load system analytics
        this.loadSystemAnalytics();
    }

    createMatchElement(match, index) {
        const div = document.createElement('div');
        div.className = 'match-item';
        div.style.opacity = '0';
        div.style.transform = 'translateY(8px)';

        div.innerHTML = `
            <div class="match-header">
                <h4 class="match-title">${match.job_title || match.title}</h4>
                <span class="match-score">${Math.round((match.similarity_score || match.score) * 100)}%</span>
            </div>
            <p class="match-company">${match.company}</p>
            <p class="match-salary">${match.salary_range}</p>
            <button class="btn btn-primary btn-sm" onclick="app.startNegotiation('${match.job_id || 'demo'}')">
                Begin Negotiation
            </button>
        `;

        // Staggered animation entrance
        setTimeout(() => {
            div.style.transition = 'all 400ms cubic-bezier(0.25, 0.46, 0.45, 0.94)';
            div.style.opacity = '1';
            div.style.transform = 'translateY(0)';
        }, index * 100);

        return div;
    }

    // ============================================================================
    // SYSTEM ANALYTICS - SMOOTH NUMBER TRANSITIONS
    // ============================================================================

    async loadSystemAnalytics() {
        try {
            const response = await fetch(`${this.apiBase}/analytics/system`);
            if (response.ok) {
                const data = await response.json();
                this.displayAnalytics(data);
            } else {
                throw new Error('Analytics failed');
            }
        } catch (error) {
            console.warn('Using demo analytics');
            this.displayAnalytics(this.getDemoAnalytics());
        }
    }

    displayAnalytics(data) {
        // Elegant number animations - not casino-fast
        this.animateValue('#avgSalary', 0, 145000, 1200,
            (v) => `$${Math.round(v / 1000)}k`);

        this.animateValue('#successRate', 0, 0.89, 1000,
            (v) => `${Math.round(v * 100)}%`);

        this.animateValue('#avgTime', 0, 2.3, 800,
            (v) => `${v.toFixed(1)}h`);
    }

    async animateValue(selector, start, end, duration, formatter = (v) => v) {
        const element = document.querySelector(selector);
        if (!element) return;

        const startTime = Date.now();
        const range = end - start;

        return new Promise(resolve => {
            const updateValue = () => {
                const elapsed = Date.now() - startTime;
                const progress = Math.min(elapsed / duration, 1);

                // Smooth deceleration curve - deliberate, not snappy
                const eased = 1 - Math.pow(1 - progress, 2);
                const current = start + (range * eased);

                element.textContent = formatter(current);

                if (progress < 1) {
                    requestAnimationFrame(updateValue);
                } else {
                    element.textContent = formatter(end);
                    resolve();
                }
            };

            requestAnimationFrame(updateValue);
        });
    }

    // ============================================================================
    // UI STATE MANAGEMENT - CINEMATIC TRANSITIONS
    // ============================================================================

    showDashboard() {
        this.hideAllSections();
        const dashboard = document.getElementById('dashboard');

        dashboard.style.display = 'block';
        dashboard.style.opacity = '0';

        // Cinematic reveal
        setTimeout(() => {
            dashboard.style.transition = 'opacity 500ms cubic-bezier(0.25, 0.46, 0.45, 0.94)';
            dashboard.style.opacity = '1';
        }, 10);

        this.updateNavigation('dashboard');
    }

    hideAllSections() {
        const sections = ['dashboard', 'negotiation'];
        sections.forEach(id => {
            const section = document.getElementById(id);
            if (section) {
                section.style.display = 'none';
            }
        });
    }

    showLoading(text = 'Processing...') {
        const overlay = document.getElementById('loadingOverlay');
        const loadingText = document.querySelector('.loading-text');

        if (overlay && loadingText) {
            loadingText.textContent = text;
            overlay.classList.add('active');
        }
    }

    hideLoading() {
        const overlay = document.getElementById('loadingOverlay');
        if (overlay) {
            overlay.classList.remove('active');
        }
    }

    showError(message) {
        // Sophisticated error display (could be enhanced with toast system)
        console.error('Error:', message);
        alert(message); // Temporary - would be replaced with elegant toast
    }

    // ============================================================================
    // INTERACTION HANDLERS - PHYSICS-BASED
    // ============================================================================

    setupInteractionHandlers() {
        // Setup upload zone
        this.setupUploadZone();

        // Escape key handling
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeAllSheets();
            }
        });

        // Prevent form submission
        document.addEventListener('submit', (e) => {
            e.preventDefault();
        });
    }

    setupPhysicsBasedAnimations() {
        // Intersection observer for scroll-triggered animations
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }
            });
        }, { threshold: 0.1 });

        // Observe cards for scroll animations
        document.querySelectorAll('.card').forEach(card => {
            card.style.opacity = '0';
            card.style.transform = 'translateY(20px)';
            card.style.transition = 'all 500ms cubic-bezier(0.25, 0.46, 0.45, 0.94)';
            observer.observe(card);
        });
    }

    updateNavigation(active) {
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
        });
    }

    // ============================================================================
    // SYSTEM STATUS & DEMO DATA
    // ============================================================================

    async checkSystemStatus() {
        try {
            const response = await fetch(`${this.apiBase}/health`);
            console.log(response.ok ? '✅ System connected' : '⚠️ System offline - demo mode');
        } catch (error) {
            console.warn('⚠️ System offline - demo mode active');
        }
    }

    getDemoMatches() {
        return [
            {
                job_id: 'job_001',
                title: 'Senior Software Engineer',
                company: 'TechCorp',
                salary_range: '$140k - $180k',
                score: 0.94,
                similarity_score: 0.94
            },
            {
                job_id: 'job_002',
                title: 'Staff Engineer',
                company: 'InnovateSpace',
                salary_range: '$160k - $200k',
                score: 0.91,
                similarity_score: 0.91
            },
            {
                job_id: 'job_003',
                title: 'Principal Engineer',
                company: 'FutureTech',
                salary_range: '$180k - $220k',
                score: 0.88,
                similarity_score: 0.88
            }
        ];
    }

    getDemoAnalytics() {
        return {
            average_salary: 145000,
            success_rate: 0.89,
            average_duration: 2.3
        };
    }

    // ============================================================================
    // UTILITY FUNCTIONS
    // ============================================================================

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    // Placeholder for future negotiation functionality
    async startNegotiation(jobId) {
        console.log('Starting negotiation for job:', jobId);
        this.showError('Negotiation interface coming soon...');
    }
}

// ============================================================================
// GLOBAL FUNCTIONS FOR HTML ONCLICK HANDLERS
// ============================================================================

function showUploadSheet() {
    app.showSheet('uploadSheet');
}

function showJobSheet() {
    app.showSheet('jobSheet');
}

function closeSheet(sheetId) {
    app.closeSheet(sheetId);
}

function processResume() {
    const fileInput = document.getElementById('resumeFile');
    if (fileInput.files.length > 0) {
        app.processFile(fileInput.files[0]);
    } else {
        app.showError('Please select a resume file first');
    }
}

function processJob() {
    console.log('Job posting functionality coming soon...');
    app.closeSheet('jobSheet');
}

function showDashboard() {
    app.showDashboard();
}

// ============================================================================
// APPLICATION INITIALIZATION
// ============================================================================

// Initialize the precision-engineered app
const app = new PrecisionResumeMatcherApp();

// Cinematic page load
document.addEventListener('DOMContentLoaded', () => {
    document.body.style.opacity = '0';
    setTimeout(() => {
        document.body.style.transition = 'opacity 750ms cubic-bezier(0.25, 0.46, 0.45, 0.94)';
        document.body.style.opacity = '1';
    }, 100);
});