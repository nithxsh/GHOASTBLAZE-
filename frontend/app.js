let isChatActive = false;
let currentModel = 'fast';

function togglePlusMenu(event) {
    const menu = document.getElementById('plusMenu');
    menu.classList.toggle('show');
    if (menu.classList.contains('show') && event && event.target) {
        const rect = event.target.getBoundingClientRect();
        menu.style.left = rect.left + 'px';
        menu.style.bottom = (window.innerHeight - rect.top + 10) + 'px';
    }
}

window.currentModelId = 'fast';

// ────────────────────────────────────────────────────────────────────────────

function toggleAiModeMenu(e) {
    e.stopPropagation();
    const menu = document.getElementById('aiModeMenu');
    if (menu) {
        menu.classList.toggle('show');
    }
}

function setAiMode(mode) {
    currentModel = mode;
    window.currentModelId = mode;
    const labels = {
        'fast': '⚡ Fast',
        'pro': '🧠 Pro',
        'vision': '👁️ Vision'
    };
    const shortLabels = {
        'fast': 'Fast',
        'pro': 'Pro',
        'vision': 'Vision'
    };
    function getModelConfig(text) {
        return {
            "text": text,
            "mode": window.pywebview ? (currentModel === 'vision' ? 'vision' : 'text') : 'mock'
        };
    }


    const labelEl = document.getElementById('aiModeLabel');
    if (labelEl) labelEl.textContent = shortLabels[mode] || 'Fast';

    // Highlight active button in menu
    const menu = document.getElementById('aiModeMenu');
    if (menu) {
        menu.querySelectorAll('button').forEach(btn => {
            btn.style.background = '';
            btn.style.color = '';
            btn.style.fontWeight = '';
        });
        const modes = ['fast', 'pro', 'vision'];
        const idx = modes.indexOf(mode);
        const btns = menu.querySelectorAll('button');
        if (btns[idx]) {
            btns[idx].style.background = 'rgba(167, 139, 250, 0.15)';
            btns[idx].style.color = '#a78bfa';
            btns[idx].style.fontWeight = '600';
        }
        menu.classList.remove('show');
    }
    
    // Check if model exists and trigger download if missing
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.check_model_exists(mode).then(exists => {
            if (!exists) {
                showDownloadOverlay(mode);
            }
        });
    }
}

function toggleSettingsMenu(event) {
    const menu = document.getElementById('settingsMenu');
    menu.classList.toggle('show');
    if (menu.classList.contains('show') && event && event.target) {
        const rect = event.target.getBoundingClientRect();
        menu.style.left = rect.left + 'px';
        menu.style.bottom = (window.innerHeight - rect.top + 10) + 'px';
    }
}

// Close menus when clicking outside
document.addEventListener('click', (e) => {
    const pm = document.getElementById('plusMenu');
    if (pm && !e.target.closest('#plusMenu') && !e.target.closest('.plus-btn')) {
        pm.classList.remove('show');
    }
    const sm = document.getElementById('settingsMenu');
    if (sm && !e.target.closest('#settingsMenu') && !e.target.closest('.settings-btn')) {
        sm.classList.remove('show');
    }
    const hm = document.getElementById('historyOptionsMenu');
    if (hm && !e.target.closest('#historyOptionsMenu') && !e.target.closest('.history-options-btn')) {
        hm.style.display = 'none';
    }
    const mm = document.getElementById('messageOptionsMenu');
    if (mm && !e.target.closest('#messageOptionsMenu') && !e.target.closest('.message-more-btn')) {
        mm.style.display = 'none';
    }
    const aim = document.getElementById('aiModeMenu');
    if (aim && !e.target.closest('#aiModeMenu') && !e.target.closest('#aiModeBtn')) {
        aim.classList.remove('show');
    }
});

function handleInput(e) {
    const text = e.target.value.trim();
    const sendBtn = document.getElementById('sendBtn');
    const micBtn = document.getElementById('micBtn');
    const aiModeBtn = document.getElementById('aiModeBtn');
    const stopBtn = document.getElementById('stopBtn');
    
    // Only toggle if stopBtn isn't showing (i.e. not generating)
    if (stopBtn && stopBtn.style.display !== 'flex') {
        if (text.length > 0 || currentAttachment) {
            sendBtn.style.display = 'flex';
            micBtn.style.display = 'none';
            if (aiModeBtn) aiModeBtn.parentElement.style.display = 'none';
        } else {
            sendBtn.style.display = 'none';
            micBtn.style.display = 'flex';
            if (aiModeBtn) aiModeBtn.parentElement.style.display = 'block';
        }
    }
}

function handleEnter(e) {
    if (e.key === 'Enter') {
        sendMessage();
    }
}

function handleSendClick() {
    sendMessage();
}

let currentAttachment = null;

function triggerUpload(type) {
    document.getElementById('plusMenu').classList.remove('show');
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.open_file_dialog(type).then(result => {
            if (result && result.filename) {
                currentAttachment = result;
                document.getElementById('attachmentName').textContent = result.filename;
                document.getElementById('attachmentPill').style.display = 'flex';
            }
        });
    } else {
        // Mock fallback
        currentAttachment = { filename: 'mock_document.txt', content: 'This is mock file content.' };
        document.getElementById('attachmentName').textContent = currentAttachment.filename;
        document.getElementById('attachmentPill').style.display = 'flex';
    }
}

function removeAttachment() {
    currentAttachment = null;
    document.getElementById('attachmentPill').style.display = 'none';
    handleInput({target: document.getElementById('chatInput')});
}

function sendMessage() {
    const overlay = document.getElementById('downloadOverlay');
    if (overlay && overlay.style.display === 'flex') {
        alert("Please wait for the model to finish downloading before sending a message.");
        return;
    }

    const input = document.getElementById('chatInput');
    const text = input.value.trim();
    if (text || currentAttachment) {
        let finalMessage = text;
        let imageData = null;
        
        if (currentAttachment) {
            if (currentAttachment.content && currentAttachment.content.startsWith('data:image/')) {
                imageData = currentAttachment.content;
                // Store local file url in history instead of huge base64
                if (currentAttachment.filepath) {
                    const fileUrl = 'file:///' + currentAttachment.filepath.replace(/\\/g, '/');
                    finalMessage = `![Attached Image](${fileUrl})\n\n` + text;
                } else {
                    finalMessage = text;
                }
            } else {
                finalMessage = `[Attached File: ${currentAttachment.filename}]\n\n${currentAttachment.content}\n\n${text}`;
            }
        }
        
        const attachCopy = currentAttachment;
        if (currentAttachment) {
            removeAttachment(); // Clear attachment after sending
        }
        
        input.value = '';
        handleInput({target: input});
        activateChatLayout();
        
        let messageToDisplay = finalMessage || text || '';
        if (imageData && !messageToDisplay.includes('![Attached Image]')) {
             messageToDisplay = `![Attached Image](${imageData})\n\n` + messageToDisplay;
        }
        
        addMessage('You', messageToDisplay);
        
        let modelId = currentModel;
        if (imageData) {
            modelId = 'vision';
            setAiMode('vision');
        }
        const webSearch = document.getElementById('webSearchToggle') ? document.getElementById('webSearchToggle').checked : false;

        // Call Python Backend
        if (window.pywebview && window.pywebview.api) {
            startTypingIndicator();
            window.pywebview.api.send_message(finalMessage, modelId, webSearch, imageData);
        } else {
            // Mock response if backend not connected
            startTypingIndicator();
            setTimeout(() => {
                stopTypingIndicator();
                addMessage('GhostBlaze', `[${modelId.toUpperCase()}${webSearch ? ' + Web Search' : ''}] GhostBlaze read your message/document and says: This looks interesting!`);
            }, 3000);
        }
    }
}

function activateChatLayout() {
    if (!isChatActive) {
        isChatActive = true;
        document.getElementById('messagesContainer').style.display = 'flex';
        document.getElementById('greetingLabel').style.display = 'none';
        document.getElementById('inputContainer').classList.add('chat-active');
        document.getElementById('chatArea').style.justifyContent = 'flex-start';
    }
}

function switchSettingsTab(tabId) {
    // nav items
    document.querySelectorAll('.settings-nav-item').forEach(t => t.classList.remove('active'));
    // panes
    document.querySelectorAll('.settings-pane').forEach(s => s.classList.remove('active'));

    const tabBtn = document.getElementById('tab-btn-' + tabId);
    const pane   = document.getElementById('section-' + tabId);
    if (tabBtn) tabBtn.classList.add('active');
    if (pane)   pane.classList.add('active');

    // Load data for specific tabs
    if (tabId === 'overview') {
        loadDynamicSkills();
    } else if (tabId === 'profile') {
        loadProfileTab();
    } else if (tabId === 'general') {
        loadToolSettings();
    } else if (tabId === 'vault') {
        loadVaultTab();
    }
}

function loadProfileTab() {
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.get_onboarding().then(data => {
            document.getElementById('profileName').value = data.name || 'User';
            document.getElementById('profileProfession').value = data.profession || 'None specified';
            document.getElementById('profileGoal').value = data.goal || 'General assistance';
        }).catch(err => console.error(err));
    }
}

function loadToolSettings() {
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.get_tool_settings().then(data => {
            if (data) {
                const ws = document.getElementById('toolToggleWebSearch');
                const la = document.getElementById('toolToggleLaunchApp');
                const ca = document.getElementById('toolToggleCloseApp');
                const wa = document.getElementById('toolToggleWhatsapp');
                if (ws) ws.checked = data.web_search !== false;
                if (la) la.checked = data.launch_app !== false;
                if (ca) ca.checked = data.close_app !== false;
                if (wa) wa.checked = data.whatsapp !== false;
            }
        }).catch(err => console.error(err));
    }
}

async function loadVaultTab() {
    const list = document.getElementById('vaultList');
    if (!list) return;
    if (!window.pywebview || !window.pywebview.api) {
        list.innerHTML = '<p style="color:#6b7280;font-size:13px;">Connect the Python backend to manage credentials.</p>';
        return;
    }
    try {
        const services = await window.pywebview.api.get_vault();
        list.innerHTML = '';
        if (!services || services.length === 0) {
            list.innerHTML = '<p style="color:#6b7280;font-size:13px;">No saved credentials yet. Add one below.</p>';
            return;
        }
        services.forEach(s => {
            const card = document.createElement('div');
            card.style.cssText = 'background:rgba(255,255,255,0.05);border:1px solid rgba(255,255,255,0.1);border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:8px;';
            card.innerHTML = `
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div style="font-weight:600;font-size:14px;color:#f3f4f6;">🔐 ${s.service}</div>
                    <button onclick="deleteVaultItem('${s.service}')" style="background:rgba(239,68,68,0.15);border:1px solid rgba(239,68,68,0.3);color:#ef4444;border-radius:6px;padding:3px 8px;cursor:pointer;font-size:12px;">Delete</button>
                </div>
                <div style="font-size:13px;color:#9ca3af;">User: <span style="color:#d1d5db;">${s.username || '—'}</span></div>
            `;
            list.appendChild(card);
        });
    } catch(e) {
        list.innerHTML = `<p style="color:#ef4444;font-size:13px;">Error loading vault: ${e}</p>`;
    }
}

async function saveVaultItem() {
    const service  = document.getElementById('vaultNewService').value.trim();
    const username = document.getElementById('vaultNewUser').value.trim();
    const password = document.getElementById('vaultNewPass').value;
    if (!service || !username || !password) { alert('All three fields are required.'); return; }
    if (!window.pywebview || !window.pywebview.api) { alert('Backend not connected.'); return; }
    const ok = await window.pywebview.api.save_vault(service, username, password);
    if (ok) {
        document.getElementById('vaultNewService').value = '';
        document.getElementById('vaultNewUser').value = '';
        document.getElementById('vaultNewPass').value = '';
        loadVaultTab();
    } else {
        alert('Failed to save credentials.');
    }
}

async function deleteVaultItem(service) {
    if (!confirm(`Delete credentials for "${service}"?`)) return;
    if (!window.pywebview || !window.pywebview.api) return;
    await window.pywebview.api.delete_vault(service);
    loadVaultTab();
}


function loadDynamicSkills() {
    const handleSkillsResponse = (res) => {
        if (!res) return;
        const skills = JSON.parse(res);
        const container = document.getElementById('dynamic-skills-container');
        if (!container) return;
        
        container.innerHTML = '';
        skills.forEach(skill => {
            const checkedStr = skill.enabled ? 'checked' : '';
            const html = `
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                    <div style="flex-grow: 1; padding-right: 15px;">
                        <h5 style="margin: 0; color: var(--text-color); font-size: 14px;">${skill.name}</h5>
                        <p style="margin: 5px 0 0; color: #9ca3af; font-size: 12px;">${skill.description}</p>
                    </div>
                    <label class="switch" style="flex-shrink: 0;">
                        <input type="checkbox" class="dynamic-skill-toggle" data-skill-name="${skill.name}" onchange="saveToolSettings()" ${checkedStr}>
                        <span class="slider round"></span>
                    </label>
            </div>
            `;
            container.innerHTML += html;
        });
    };
    
    if (window.api_bridge && window.api_bridge.proxy_get_available_skills) {
        window.api_bridge.proxy_get_available_skills(handleSkillsResponse);
    } else if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.proxy_get_available_skills().then(handleSkillsResponse).catch(err => {
            console.error("Error loading skills:", err);
        });
    }
}

function saveToolSettings() {
    if (window.pywebview && window.pywebview.api) {
        const settings = {};
        const toggles = document.querySelectorAll('.dynamic-skill-toggle');
        toggles.forEach(toggle => {
            settings[toggle.dataset.skillName] = toggle.checked;
        });
        window.pywebview.api.save_tool_settings(JSON.stringify(settings)).catch(err => console.error(err));
    }
}

function openCreateSkillModal() {
    document.getElementById('createSkillModal').style.display = 'flex';
}

function closeCreateSkillModal() {
    document.getElementById('createSkillModal').style.display = 'none';
    document.getElementById('newSkillName').value = '';
}

function saveNewSkill() {
    const name = document.getElementById('newSkillName').value.trim();
    const code = document.getElementById('newSkillCode').value.trim();
    
    if (!name) {
        alert("Please enter a skill name.");
        return;
    }
    
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.proxy_create_skill(name, code).then(res => {
            const data = JSON.parse(res);
            if (data.status === "success") {
                alert(`Skill ${data.file} created successfully! Restart the app to use it.`);
                closeCreateSkillModal();
                loadDynamicSkills();
            } else {
                alert("Error creating skill: " + data.message);
            }
        });
    }
}

function retryOnboarding() {
    closeSettingsView();
    document.getElementById('onboardingOverlay').style.display = 'flex';
    document.getElementById('onboardingOverlay').style.opacity = '1';
    nextOnboardingStep(1);
}

function resetChatLayout() {
    isChatActive = false;
    document.getElementById('greetingLabel').style.display = 'block';
    document.getElementById('messagesContainer').style.display = 'none';
    const messages = document.getElementById('messagesContainer').querySelectorAll('.message');
    messages.forEach(msg => msg.remove());
    document.getElementById('inputContainer').classList.remove('chat-active');
    document.getElementById('chatArea').style.justifyContent = 'center';
}

function addMessage(sender, text) {
    activateChatLayout();

    if (sender === 'GhostBlaze') {
        if (!text.includes('[📥 Loading') && !text.includes('[♻️ Unloading') && !text.includes('[🌐 Searching') && !text.includes('🤖 **System:**')) {
            stopTypingIndicator();
            
            // Clean up temporary system/loading messages to keep chat clean
            const aiMessages = document.querySelectorAll('.message.ai');
            aiMessages.forEach(msg => {
                if (msg.innerText.includes('[📥 Loading') || msg.innerText.includes('[♻️ Unloading') || msg.innerText.includes('[🌐 Searching')) {
                    msg.remove();
                }
            });
        }
    }

    const container = document.getElementById('messagesContainer');
    const msgDiv = document.createElement('div');
    const isUser = sender === 'You';
    msgDiv.className = `message ${isUser ? 'user' : 'ai'}`;
    
// Parse Markdown (Bold, Code Blocks, Line Breaks)
function parseMarkdown(rawText) {
    let html = rawText.replace(/</g, "&lt;").replace(/>/g, "&gt;");
    
    // Match code blocks: ```lang ... ```
    html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (match, lang, code) => {
        let runBtnHtml = '';
        if (lang.toLowerCase() === 'python' || lang.toLowerCase() === 'py') {
            const encodedCode = encodeURIComponent(code);
            runBtnHtml = `<button class="run-code-btn" onclick="executeCode(decodeURIComponent('${encodedCode}'))" style="background:#10b981; color:white; border:none; padding:4px 8px; border-radius:4px; font-size:12px; cursor:pointer; margin-right:8px;">▶ Run Code</button>`;
        }
        return `<div style="background:#1e1e1e; padding:10px; border-radius:8px; margin:10px 0; font-family:monospace; font-size:13px; position:relative;">
                    <div style="display:flex; justify-content:flex-end; margin-bottom:5px;">
                        ${runBtnHtml}
                        <button onclick="navigator.clipboard.writeText(decodeURIComponent('${encodeURIComponent(code)}'))" style="background:#3b82f6; color:white; border:none; padding:4px 8px; border-radius:4px; font-size:12px; cursor:pointer;">Copy</button>
                    </div>
                    <pre style="margin:0; overflow-x:auto;"><code>${code}</code></pre>
                </div>`;
    });
    
    html = html.replace(/\*\*(.*?)\*\*/g, '<b>$1</b>');
    html = html.replace(/\n/g, '<br>');
    
    // Match images: ![alt](url)
    html = html.replace(/\!\[(.*?)\]\((.*?)\)/g, '<img src="$2" alt="$1" style="max-width: 300px; border-radius: 12px; display: block; margin-bottom: 10px; max-height: 300px; object-fit: contain;">');
    
    return html;
}

    let formattedText = parseMarkdown(text);
    
    // Create a container for the text content so we can swap it
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.innerHTML = formattedText;
    msgDiv.appendChild(contentDiv);
    
    // Store data for TTS/Raw mode
    msgDiv.dataset.rawText = text;
    msgDiv.dataset.isRawMode = "false";
    
    if (!isUser) {
        const actionDiv = document.createElement('div');
        actionDiv.className = 'message-actions';
        
        const svgLike = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"></path></svg>`;
        const svgUnlike = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3zm7-13h3a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-3"></path></svg>`;
        const svgCopy = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>`;
        const svgCheck = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>`;
        const svgHeart = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>`;
        const svgTrash = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>`;
        const svgMore = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="1"></circle><circle cx="12" cy="5" r="1"></circle><circle cx="12" cy="19" r="1"></circle></svg>`;

        const likeBtn = document.createElement('button');
        likeBtn.innerHTML = svgLike;
        
        const unlikeBtn = document.createElement('button');
        unlikeBtn.innerHTML = svgUnlike;
        
        const copyBtn = document.createElement('button');
        copyBtn.innerHTML = svgCopy;
        
        const favBtn = document.createElement('button');
        favBtn.innerHTML = svgHeart;
        
        const trashBtn = document.createElement('button');
        trashBtn.innerHTML = svgTrash;
        
        const moreBtn = document.createElement('button');
        moreBtn.className = 'message-more-btn';
        moreBtn.innerHTML = svgMore;

        copyBtn.onclick = () => {
            copyToClipboard(msgDiv.dataset.rawText);
            copyBtn.innerHTML = svgCheck;
            setTimeout(() => copyBtn.innerHTML = svgCopy, 2000);
        };
        
        likeBtn.onclick = () => {
            likeBtn.style.color = '#3b82f6';
            unlikeBtn.style.color = '#a0a0a0';
            likeBtn.classList.remove('animate-pop');
            void likeBtn.offsetWidth;
            likeBtn.classList.add('animate-pop');
            if (window.pywebview && window.pywebview.api) {
                window.pywebview.api.proxy_feedback_tone("like", msgDiv.dataset.rawText);
            }
        };
        
        unlikeBtn.onclick = () => {
            unlikeBtn.style.color = '#ef4444';
            likeBtn.style.color = '#a0a0a0';
            unlikeBtn.classList.remove('animate-pop');
            void unlikeBtn.offsetWidth;
            unlikeBtn.classList.add('animate-pop');
            if (window.pywebview && window.pywebview.api) {
                window.pywebview.api.feedback_tone("unlike", msgDiv.dataset.rawText);
            }
        };

        favBtn.onclick = async () => {
            favBtn.style.color = '#ef4444';
            favBtn.classList.add('animate-pop');
            if (window.pywebview) {
                await window.pywebview.api.proxy_add_favorite(msgDiv.dataset.rawText);
                alert("Saved to Favorites in Activity Dashboard!");
            }
        };

        trashBtn.onclick = async () => {
            if(!confirm("Move this message to the Recycle Bin?")) return;
            msgDiv.remove();
            if (window.pywebview) {
                await window.pywebview.api.proxy_delete_message_by_text(msgDiv.dataset.rawText);
            }
        };

        actionDiv.appendChild(likeBtn);
        actionDiv.appendChild(unlikeBtn);
        actionDiv.appendChild(copyBtn);
        actionDiv.appendChild(favBtn);
        actionDiv.appendChild(trashBtn);
        msgDiv.appendChild(actionDiv);
    }
    
    container.appendChild(msgDiv);
    
    // Scroll to bottom
    const chatArea = document.getElementById('chatArea');
    chatArea.scrollTop = chatArea.scrollHeight;
}

function startNewChat() {
    resetChatLayout();
    if (window.chatBridge && window.chatBridge.proxy_new_chat) {
        window.chatBridge.proxy_new_chat();
    }
}

// Tool Approval Dialog functions
function showToolApprovalDialog(toolName, toolArg) {
    document.getElementById('approvalToolName').textContent = toolName;
    document.getElementById('approvalToolArg').textContent = toolArg;
    document.getElementById('toolApprovalModal').style.display = 'flex';
}

function resolveToolApproval(approved) {
    document.getElementById('toolApprovalModal').style.display = 'none';
    if (window.chatBridge && window.chatBridge.proxy_resolve_tool_approval) {
        window.chatBridge.proxy_resolve_tool_approval(approved);
    }
}

// GitHub OAuth functions
function startGitHubOAuth() {
    let btn = document.getElementById('githubAuthBtn');
    if(btn) {
        btn.innerHTML = '<span class="material-icons text-[16px] animate-spin">autorenew</span> Connecting...';
    }
    if (window.chatBridge && window.chatBridge.proxy_start_github_oauth) {
        window.chatBridge.proxy_start_github_oauth();
    }
}

window.githubOAuthSuccess = function() {
    let btn = document.getElementById('githubAuthBtn');
    if(btn) {
        btn.innerHTML = '<span class="material-icons text-[16px]">check_circle</span> Connected';
        btn.classList.remove('bg-[#2ea043]', 'hover:bg-[#2c974b]');
        btn.classList.add('bg-surface-container-high', 'text-primary', 'border', 'border-primary/50');
    }
};

function switchNav(nav) {
    if (nav === 'browser') {
        if (window.pywebview && window.pywebview.api) {
            window.pywebview.api.open_browser();
        }
        return;
    }

    let chatBtn = document.getElementById('nav-chat');
    let browserBtn = document.getElementById('nav-browser');
    let dashBtn = document.getElementById('nav-dashboard');

    if (chatBtn) chatBtn.classList.remove('active');
    if (browserBtn) browserBtn.classList.remove('active');
    if (dashBtn) dashBtn.classList.remove('active');

    let chatView = document.getElementById('chatView');
    let dashboardView = document.getElementById('dashboardView');

    if (chatView) {
        chatView.classList.add('hidden');
        chatView.classList.remove('flex');
    }
    if (dashboardView) {
        dashboardView.classList.add('hidden');
        dashboardView.classList.remove('flex');
    }

    if (nav === 'chat') {
        if (chatBtn) chatBtn.classList.add('active');
        if (chatView) {
            chatView.classList.remove('hidden');
            chatView.classList.add('flex');
        }
    } else if (nav === 'dashboard') {
        if (dashBtn) dashBtn.classList.add('active');
        if (dashboardView) {
            dashboardView.classList.remove('hidden');
            dashboardView.classList.add('flex');
        }
    }
}

// WebSocket connection to Gateway
let ws = null;
function connectGateway() {
    ws = new WebSocket('ws://127.0.0.1:18790');
    ws.onopen = () => {
        appendTerm('<span class="term-prompt">➜</span> Connected to OpenClaw WebSocket Gateway.', 'term-success');
    };
    ws.onmessage = (e) => {
        try {
            let data = JSON.parse(e.data);
            if (data.type === 'system_log') {
                appendTerm('<span class="term-prompt">⚡</span> ' + data.content, 'term-system');
            } else if (data.type === 'agent_stream') {
                appendTerm('<span class="term-prompt">🤖</span> ' + (data.chunk.chunk || data.chunk), 'term-agent');
            }
        } catch(err) {}
    };
    ws.onclose = () => {
        appendTerm('<span class="term-prompt">➜</span> Disconnected from Gateway.', 'term-error');
        setTimeout(connectGateway, 3000);
    };
}
function appendTerm(html, className) {
    let out = document.getElementById('termOut');
    if(!out) return;
    let div = document.createElement('div');
    div.className = 'term-line ' + (className || '');
    div.innerHTML = html;
    out.appendChild(div);
    out.scrollTop = out.scrollHeight;
}
setTimeout(connectGateway, 1000);

function loadHistory(sessions) {
    const list = document.getElementById('historyList');
    list.innerHTML = '';
    
    // Sort so pinned sessions appear at the top
    const sortedSessions = [...sessions].sort((a, b) => {
        if (a.pinned && !b.pinned) return -1;
        if (!a.pinned && b.pinned) return 1;
        return 0;
    });
    
    sortedSessions.forEach(session => {
        const itemDiv = document.createElement('div');
        itemDiv.style.display = 'flex';
        itemDiv.style.alignItems = 'center';
        itemDiv.style.marginBottom = '5px';
        
        const btn = document.createElement('button');
        btn.className = 'history-item';
        btn.textContent = (session.pinned ? '📌 ' : '') + session.title;
        btn.style.flexGrow = '1';
        btn.onclick = () => {
            if (window.pywebview && window.pywebview.api) {
                window.pywebview.api.load_session(session.id);
            }
        };
        
        const optionsBtn = document.createElement('button');
        optionsBtn.className = 'history-options-btn';
        optionsBtn.innerHTML = '&#8942;'; // 3 vertical dots
        optionsBtn.style.background = 'transparent';
        optionsBtn.style.border = 'none';
        optionsBtn.style.color = '#a0a0a0';
        optionsBtn.style.cursor = 'pointer';
        optionsBtn.style.padding = '10px 5px';
        optionsBtn.onclick = (e) => {
            e.stopPropagation();
            showHistoryOptions(session.id, e.target);
        };
        
        itemDiv.appendChild(btn);
        itemDiv.appendChild(optionsBtn);
        list.appendChild(itemDiv);
    });
}

let currentHistorySessionId = null;

function showHistoryOptions(sessionId, targetElement) {
    currentHistorySessionId = sessionId;
    const menu = document.getElementById('historyOptionsMenu');
    const rect = targetElement.getBoundingClientRect();
    
    menu.style.display = 'flex';
    menu.style.bottom = 'auto';
    menu.style.top = rect.bottom + 'px';
    menu.style.left = (rect.left - 200) + 'px';
}

window.historyAction = function(action) {
    document.getElementById('historyOptionsMenu').style.display = 'none';
    if (!currentHistorySessionId || !window.pywebview || !window.pywebview.api) return;
    
    if (action === 'pin') {
        window.pywebview.api.toggle_pin(currentHistorySessionId);
    } else if (action === 'delete') {
        window.pywebview.api.delete_session(currentHistorySessionId);
    } else if (action === 'rename') {
        const newName = prompt("Enter new name for conversation:");
        if (newName && newName.trim() !== "") {
            window.pywebview.api.rename_session(currentHistorySessionId, newName.trim());
        }
    } else if (action === 'share') {
        window.pywebview.api.share_session(currentHistorySessionId);
    } else if (action === 'merge') {
        // "merge" is the ID we used for the "Add to Notebook" button in HTML
        window.pywebview.api.add_to_notebook(currentHistorySessionId);
    }
}

// Global functions for Python backend to call
window.receiveMessageChunk = function(chunk) {
    // For simplicity, we just add a new message or append to the last one.
    // In a real app we'd have a streaming ID. 
    // Here we will just let Python send the full message for now.
}

window.receiveFullMessage = function(text) {
    addMessage('GhostBlaze', text);
}

window.loadSessionHistory = function(messages) {
    resetChatLayout();
    activateChatLayout();
    messages.forEach(msg => {
        addMessage(msg.role === 'user' ? 'You' : 'GhostBlaze', msg.content);
    });
}

// --- Message More Options Logic ---
let currentMessageDiv = null;

function showMessageOptions(msgDiv, targetElement) {
    currentMessageDiv = msgDiv;
    const menu = document.getElementById('messageOptionsMenu');
    const rect = targetElement.getBoundingClientRect();
    
    menu.style.display = 'flex';
    menu.style.top = rect.bottom + 'px';
    menu.style.left = (rect.left - 120) + 'px';
}

window.messageAction = function(action) {
    document.getElementById('messageOptionsMenu').style.display = 'none';
    if (!currentMessageDiv) return;
    
    const rawText = currentMessageDiv.dataset.rawText;
    const contentDiv = currentMessageDiv.querySelector('.message-content');
    
    if (action === 'read_aloud') {
        const utterance = new SpeechSynthesisUtterance(rawText);
        // Try to find a British/Jarvis-like voice
        const voices = speechSynthesis.getVoices();
        const jarvisVoice = voices.find(v => v.name.includes('UK English Male') || v.name.includes('George') || v.lang === 'en-GB');
        if (jarvisVoice) utterance.voice = jarvisVoice;
        speechSynthesis.speak(utterance);
        
        // Note: For EXE deployment, we will package an offline voice model (like pyttsx3 or Piper)
        // and call Python API here instead.
        
    } else if (action === 'export') {
        const blob = new Blob([rawText], { type: 'text/markdown' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'GhostBlaze_Response.md';
        a.click();
        URL.revokeObjectURL(url);
        
    } else if (action === 'view_raw') {
        if (currentMessageDiv.dataset.isRawMode === "false") {
            contentDiv.innerText = rawText;
            currentMessageDiv.dataset.isRawMode = "true";
        } else {
            contentDiv.innerHTML = rawText.replace(/\\n/g, '<br>').replace(/\\*\\*(.*?)\\*\\*/g, '<b>$1</b>');
            currentMessageDiv.dataset.isRawMode = "false";
        }
    } else if (action === 'favorite') {
        alert('Message saved to Favorites!');
    } else if (action === 'report') {
        alert('Issue reported to improve the model. Thank you!');
    }
}

// --- Settings Modal Logic ---
function openSettingsView() {
    const modal = document.getElementById('settingsModal');
    if (!modal) return;
    modal.style.display = 'flex';
    // Allow display:flex to paint before adding .show for the opacity transition
    requestAnimationFrame(() => {
        requestAnimationFrame(() => modal.classList.add('show'));
    });
    switchSettingsTab('activity');
    loadDynamicSkills();
    // Close any open popups
    const popup = document.getElementById('settingsMenu');
    if (popup) popup.classList.remove('show');
}

function closeSettingsView() {
    const modal = document.getElementById('settingsModal');
    if (!modal) return;
    modal.classList.remove('show');
    setTimeout(() => { modal.style.display = 'none'; }, 320);
}

function handleSettingsOverlayClick(e) {
    // Close if clicking the backdrop (not the card)
    if (e.target === e.currentTarget) closeSettingsView();
}

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    if (sidebar) {
        sidebar.classList.toggle('collapsed');
    }
}


// --- Initialize Settings Listeners ---
document.addEventListener('DOMContentLoaded', () => {
    // Check for AI Model
    setTimeout(() => {
        if (window.pywebview && window.pywebview.api) {
            window.pywebview.api.check_model_exists("fast").then(exists => {
                if (!exists) {
                    document.getElementById('downloadOverlay').style.display = 'flex';
                    document.getElementById('downloadStatusText').innerText = "Model not found. Preparing to download...";
                    window.pywebview.api.download_model("fast");
                }
            });
        }
    }, 1000); // Wait 1 second for pywebview bridge to be fully ready

    // Listen for model switching to trigger downloads for "pro" model
    const modelSelect = document.getElementById('modelSelect');
    if (modelSelect) {
        modelSelect.addEventListener('change', (e) => {
            const selectedModel = e.target.value;
            if (window.pywebview && window.pywebview.api) {
                window.pywebview.api.check_model_exists(selectedModel).then(exists => {
                    if (!exists) {
                        document.getElementById('downloadOverlay').style.display = 'flex';
                        document.getElementById('downloadStatusText').innerText = `Model '${selectedModel}' not found. Preparing to download...`;
                        window.pywebview.api.download_model(selectedModel);
                    }
                });
            }
        });
    }

    // Theme swatches
    const themeSwatches = document.querySelectorAll('.color-swatch');
    themeSwatches.forEach(swatch => {
        swatch.addEventListener('click', (e) => {
            themeSwatches.forEach(s => s.classList.remove('active'));
            swatch.classList.add('active');
            const color = swatch.style.background || swatch.style.backgroundColor;
            document.documentElement.style.setProperty('--accent-color', color);
        });
    });

    // Font size slider
    const fontSlider = document.querySelector('.modern-slider');
    if (fontSlider) {
        fontSlider.addEventListener('input', (e) => {
            const size = e.target.value + 'px';
            document.documentElement.style.setProperty('--base-font-size', size);
        });
    }

    // Dark mode toggle
    const darkModeToggle = document.getElementById('darkModeToggle');
    if (darkModeToggle) {
        darkModeToggle.addEventListener('change', (e) => {
            const theme = e.target.checked ? 'dark' : 'light';
            if (e.target.checked) {
                document.body.classList.remove('light-mode');
            } else {
                document.body.classList.add('light-mode');
            }
            if (window.pywebview && window.pywebview.api && window.pywebview.api.set_theme) {
                window.pywebview.api.set_theme(theme);
            }
        });
    }
});

// Load stored theme when Python bridge is ready
window.addEventListener('pywebviewready', () => {
    if (window.pywebview && window.pywebview.api && window.pywebview.api.get_theme) {
        window.pywebview.api.get_theme().then(theme => {
            const darkModeToggle = document.getElementById('darkModeToggle');
            const isDark = theme !== 'light';
            if (darkModeToggle) {
                darkModeToggle.checked = isDark;
            }
            if (isDark) {
                document.body.classList.remove('light-mode');
            } else {
                document.body.classList.add('light-mode');
            }
        });
    }
});

// --- Theme Actions ---
function changeBubbleStyle() {
    const select = document.getElementById('bubbleStyleSelect');
    if (!select) return;
    
    const style = select.value;
    const body = document.body;
    
    body.classList.remove('theme-classic', 'theme-minimal', 'theme-hacker');
    if (style !== 'classic') {
        body.classList.add('theme-' + style);
    }
}

// --- Sandbox Execution ---
function executeCode(code) {
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.execute_python(code).then(result => {
            if (result.status === 'blocked') {
                alert("⚠️ HARMFUL CODE DETECTED: Execution blocked to protect your laptop.\\n\\nReason: " + result.reason);
            } else if (result.status === 'success') {
                addMessage('GhostBlaze', "Sandbox Output:\\n```\\n" + result.output + "\\n```");
            } else {
                addMessage('GhostBlaze', "Sandbox Error:\\n```\\n" + result.output + "\\n```");
            }
        });
    } else {
        alert("Backend not connected. Cannot run code.");
    }
}

// --- Voice Mode ---
let recognition = null;
let isListening = false;

function toggleVoiceMode() {
    const overlay = document.getElementById('voiceModeOverlay');
    if (!overlay) return;
    
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
        alert("Voice recognition is not supported in this browser environment.");
        return;
    }
    
    if (isListening) {
        if (recognition) recognition.stop();
        return;
    }
    
    overlay.style.display = 'flex';
    const h1 = overlay.querySelector('h1');
    if (h1) h1.textContent = "GhostBlaze is listening...";
    
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = 'en-US';
    
    recognition.onstart = function() {
        isListening = true;
    };
    
    recognition.onresult = function(event) {
        let interimTranscript = '';
        let finalTranscript = '';
        
        for (let i = event.resultIndex; i < event.results.length; ++i) {
            if (event.results[i].isFinal) {
                finalTranscript += event.results[i][0].transcript;
            } else {
                interimTranscript += event.results[i][0].transcript;
            }
        }
        
        if (h1) h1.textContent = finalTranscript || interimTranscript || "Listening...";
        
        if (finalTranscript) {
            document.getElementById('chatInput').value = finalTranscript;
            handleInput({target: document.getElementById('chatInput')});
        }
    };
    
    recognition.onerror = function(event) {
        if (h1) h1.textContent = "Error: " + event.error;
        setTimeout(() => {
            overlay.style.display = 'none';
            isListening = false;
        }, 2000);
    };
    
    recognition.onend = function() {
        overlay.style.display = 'none';
        isListening = false;
        const input = document.getElementById('chatInput').value;
        if (input.trim() !== '') {
            handleSendClick();
        }
    };
    
    recognition.start();
}

function copyToClipboard(text) {
    if (window.pywebview && window.pywebview.api && window.pywebview.api.proxy_copy_to_clipboard) {
        window.pywebview.api.proxy_copy_to_clipboard(text);
        return;
    }
    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).catch(err => fallbackCopyTextToClipboard(text));
    } else {
        fallbackCopyTextToClipboard(text);
    }
}

function fallbackCopyTextToClipboard(text) {
    const textArea = document.createElement("textarea");
    textArea.value = text;
    textArea.style.top = "0";
    textArea.style.left = "0";
    textArea.style.position = "fixed";
    document.body.appendChild(textArea);
    textArea.focus();
    textArea.select();
    try {
        document.execCommand('copy');
    } catch (err) {
        console.error('Fallback: Oops, unable to copy', err);
    }
    document.body.removeChild(textArea);
}

// --- LLM Downloading Progress ---
window.updateDownloadProgress = function(percent, message) {
    const overlay = document.getElementById('downloadOverlay');
    if (overlay && overlay.style.display === 'none') {
        overlay.style.display = 'flex';
    }
    
    const statusText = document.getElementById('downloadStatusText');
    if (statusText) statusText.innerText = message;
    
    if (percent >= 0) {
        const progressBar = document.getElementById('downloadProgressBar');
        const percentText = document.getElementById('downloadPercentText');
        if (progressBar) progressBar.style.width = percent + '%';
        if (percentText) percentText.innerText = percent + '%';
    }
    
    if (percent === 100) {
        setTimeout(() => {
            if (overlay) overlay.style.display = 'none';
        }, 1500); // Hide after a short delay
    }
}

// --- Browser & Download UI ---
function showDownloadOverlay(modelId) {
    const overlay = document.getElementById('downloadOverlay');
    if (overlay) {
        overlay.style.display = 'flex';
        document.getElementById('downloadStatusText').innerText = `Model '${modelId}' not found. Preparing to download...`;
        
        // Trigger the actual download in the backend
        if (window.pywebview && window.pywebview.api) {
            window.pywebview.api.download_model(modelId);
        }
    }
}

function openBrowserWindow() {
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.open_browser();
    } else {
        alert("Browser window would open here!");
    }
}

// --- Typing Indicator Logic ---
function startTypingIndicator() {
    activateChatLayout();
    const loader = document.getElementById('typingIndicator');
    if (loader) {
        if (loader.parentElement) {
            loader.parentElement.appendChild(loader);
        }
        loader.style.display = 'flex';
    }
    
    // Swap Send/Mic button for Stop Button
    const sendBtn = document.getElementById('sendBtn');
    const micBtn = document.getElementById('micBtn');
    const aiModeBtn = document.getElementById('aiModeBtn');
    const stopBtn = document.getElementById('stopBtn');
    
    if(sendBtn) sendBtn.style.display = 'none';
    if(micBtn) micBtn.style.display = 'none';
    if(aiModeBtn) aiModeBtn.parentElement.style.display = 'none';
    if(stopBtn) stopBtn.style.display = 'flex';
    
    const chatArea = document.getElementById('chatArea');
    if(chatArea) {
        const isNearBottom = chatArea.scrollHeight - chatArea.clientHeight - chatArea.scrollTop < 100;
        if(isNearBottom) {
            setTimeout(() => {
                chatArea.scrollTop = chatArea.scrollHeight;
            }, 50);
        }
    }
}

// --- Streaming Logic ---
function createStreamingMessage(msgId) {
    activateChatLayout();
    stopTypingIndicator(); // We have started receiving tokens
    
    // Clean up temporary messages just like addMessage does
    const aiMessages = document.querySelectorAll('.message.ai');
    aiMessages.forEach(msg => {
        if (msg.innerText.includes('[📥 Loading') || msg.innerText.includes('[♻️ Unloading') || msg.innerText.includes('[🌐 Searching')) {
            msg.remove();
        }
    });

    const container = document.getElementById('messagesContainer');
    const msgDiv = document.createElement('div');
    msgDiv.className = 'message ai';
    msgDiv.id = 'stream-' + msgId;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.innerHTML = '';
    msgDiv.appendChild(contentDiv);
    
    msgDiv.dataset.rawText = '';
    msgDiv.dataset.isRawMode = "false";
    
    // Adding message actions early
    const actionDiv = document.createElement('div');
    actionDiv.className = 'message-actions';
    
    const svgLike = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"></path></svg>`;
    const svgCopy = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>`;
    
    const likeBtn = document.createElement('button');
    likeBtn.innerHTML = svgLike;
    
    const copyBtn = document.createElement('button');
    copyBtn.innerHTML = svgCopy;
    copyBtn.onclick = () => {
        navigator.clipboard.writeText(msgDiv.dataset.rawText);
        copyBtn.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>`;
        setTimeout(() => copyBtn.innerHTML = svgCopy, 2000);
    };
    
    actionDiv.appendChild(likeBtn);
    actionDiv.appendChild(copyBtn);
    msgDiv.appendChild(actionDiv);
    
    container.appendChild(msgDiv);
    
    const chatArea = document.getElementById('chatArea');
    if(chatArea) {
        setTimeout(() => { chatArea.scrollTop = chatArea.scrollHeight; }, 50);
    }
}

function appendStreamingChunk(msgId, textChunk) {
    const msgDiv = document.getElementById('stream-' + msgId);
    if (!msgDiv) return;
    
    msgDiv.dataset.rawText += textChunk;
    
    const contentDiv = msgDiv.querySelector('.message-content');
    if (contentDiv) {
        contentDiv.innerHTML = parseMarkdown(msgDiv.dataset.rawText);
    }
    
    const chatArea = document.getElementById('chatArea');
    if(chatArea) {
        const isNearBottom = chatArea.scrollHeight - chatArea.clientHeight - chatArea.scrollTop < 100;
        if(isNearBottom) chatArea.scrollTop = chatArea.scrollHeight;
    }
}

function parseMarkdown(rawText) {
    let html = rawText.replace(/</g, "&lt;").replace(/>/g, "&gt;");
    
    // Match code blocks: ```lang ... ```
    html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (match, lang, code) => {
        let runBtnHtml = '';
        if (lang.toLowerCase() === 'python' || lang.toLowerCase() === 'py') {
            const encodedCode = encodeURIComponent(code);
            runBtnHtml = `<button class="run-code-btn" onclick="executeCode(decodeURIComponent('${encodedCode}'))" style="background:#10b981; color:white; border:none; padding:4px 8px; border-radius:4px; font-size:12px; cursor:pointer; margin-right:8px;">▶ Run Code</button>`;
        }
        return `<div style="background:#1e1e1e; padding:10px; border-radius:8px; margin:10px 0; font-family:monospace; font-size:13px; position:relative;">
                    <div style="display:flex; justify-content:flex-end; margin-bottom:5px;">
                        ${runBtnHtml}
                        <button onclick="navigator.clipboard.writeText(decodeURIComponent('${encodeURIComponent(code)}'))" style="background:#3b82f6; color:white; border:none; padding:4px 8px; border-radius:4px; font-size:12px; cursor:pointer;">Copy</button>
                    </div>
                    <pre style="margin:0; overflow-x:auto;"><code>${code}</code></pre>
                </div>`;
    });
    
    html = html.replace(/\*\*(.*?)\*\*/g, '<b>$1</b>');
    html = html.replace(/\n/g, '<br>');
    
    // Match images: ![alt](url)
    html = html.replace(/\!\[(.*?)\]\((.*?)\)/g, '<img src="$2" alt="$1" style="max-width: 300px; border-radius: 12px; display: block; margin-bottom: 10px; max-height: 300px; object-fit: contain;">');
    
    return html;
}

function stopTypingIndicator() {
    const loader = document.getElementById('typingIndicator');
    if (loader) loader.style.display = 'none';
    
    const stopBtn = document.getElementById('stopBtn');
    if(stopBtn) stopBtn.style.display = 'none';
    
    // Trigger input to restore normal state (Send vs Mic)
    const chatInput = document.getElementById('chatInput');
    if (chatInput) handleInput({target: chatInput});
}

function finishStreamingMessage() {
    stopTypingIndicator();
}

window.enableInput = function() {
    stopTypingIndicator();
};

function stopGeneration() {
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.stop_generation();
    }
    stopTypingIndicator();
}

// --- Top Nav Header Logic ---
function switchNav(tab) {
    const tabs = document.querySelectorAll('.nav-tab');
    tabs.forEach(t => t.classList.remove('active'));
    
    const target = document.getElementById('nav-' + tab);
    if (target) {
        target.classList.add('active');
        
        // Move Cursor
        const cursor = document.getElementById('navCursor');
        if (cursor) {
            cursor.style.left = target.offsetLeft + 'px';
            cursor.style.width = target.offsetWidth + 'px';
        }
    }
    
    if (tab === 'browser') {
        openBrowserWindow();
    }
}

// Initialize nav cursor on load
document.addEventListener('DOMContentLoaded', () => {
    setTimeout(() => {
        const activeTab = document.querySelector('.nav-tab.active');
        const cursor = document.getElementById('navCursor');
        if (activeTab && cursor) {
            cursor.style.left = activeTab.offsetLeft + 'px';
            cursor.style.width = activeTab.offsetWidth + 'px';
        }
    }, 100);
    
    // Check onboarding after a slight delay to ensure pywebview is ready
    setTimeout(checkOnboarding, 500);
    setTimeout(loadPersonalizedGreeting, 600);
});

// --- First Time Onboarding Logic ---
function checkOnboarding() {
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.check_onboarding().then(isComplete => {
            if (!isComplete) {
                document.getElementById('onboardingOverlay').style.display = 'flex';
                document.getElementById('obName').focus();
            }
        }).catch(err => console.error("Onboarding check failed", err));
    } else {
        // Retry if pywebview isn't loaded yet
        setTimeout(checkOnboarding, 500);
    }
}

function nextOnboardingStep(stepNum) {
    document.querySelectorAll('.onboarding-step').forEach(el => el.classList.remove('active'));
    document.getElementById('onboardingStep' + stepNum).classList.add('active');
    
    if(stepNum === 1) document.getElementById('obName').focus();
    if(stepNum === 2) document.getElementById('obProfession').focus();
    if(stepNum === 3) document.getElementById('obGoal').focus();
}

function finishOnboarding() {
    const name = document.getElementById('obName').value.trim() || 'User';
    const profession = document.getElementById('obProfession').value.trim() || 'None specified';
    const goal = document.getElementById('obGoal').value.trim() || 'General assistance';
    
    const payload = JSON.stringify({
        name: name,
        profession: profession,
        goal: goal
    });
    
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.save_onboarding(payload);
    }
    
    // Fade out overlay
    const overlay = document.getElementById('onboardingOverlay');
    overlay.style.opacity = '0';
    setTimeout(() => {
        overlay.style.display = 'none';
        addMessage('GhostBlaze', `🤖 **System:** Hello ${name}! I have successfully personalized your profile. I am ready to help you as a ${profession} with your goal to ${goal}.`);
        loadPersonalizedGreeting();
    }, 500);
}



// --- Vault Logic ---
async function loadVault() {
    if (!window.pywebview || !window.pywebview.api.get_vault) return;
    try {
        const vaultData = await window.pywebview.api.get_vault();
        const container = document.getElementById('vaultList');
        container.innerHTML = '';
        
        if (vaultData.length === 0) {
            container.innerHTML = '<p style="color: #9ca3af; grid-column: 1 / -1;">No credentials saved yet.</p>';
            return;
        }
        
        vaultData.forEach(item => {
            const card = document.createElement('div');
            card.style.background = 'rgba(255,255,255,0.05)';
            card.style.padding = '15px';
            card.style.borderRadius = '10px';
            card.style.border = '1px solid var(--border-color)';
            card.style.display = 'flex';
            card.style.flexDirection = 'column';
            card.style.gap = '10px';
            card.innerHTML = `
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <strong style="font-size: 16px;">${item.service}</strong>
                    <button onclick="deleteVaultItem('${item.service}')" style="background: none; border: none; color: #ef4444; cursor: pointer; padding: 5px;">Delete</button>
                </div>
                <div style="font-size: 13px; color: #9ca3af;">Username: ${item.username || 'Hidden'}</div>
                <div style="font-size: 13px; color: #9ca3af;">Password: ••••••••••</div>
            `;
            container.appendChild(card);
        });
    } catch(e) {
        console.error("Failed to load vault:", e);
    }
}

async function saveVaultItem() {
    const srv = document.getElementById('vaultNewService').value.trim();
    const usr = document.getElementById('vaultNewUser').value.trim();
    const pwd = document.getElementById('vaultNewPass').value.trim();
    
    if (!srv || !usr || !pwd) {
        alert("Please fill in all fields.");
        return;
    }
    
    if (!window.pywebview) return;
    const ok = await window.pywebview.api.save_vault(srv, usr, pwd);
    if (ok) {
        document.getElementById('vaultNewService').value = '';
        document.getElementById('vaultNewUser').value = '';
        document.getElementById('vaultNewPass').value = '';
        loadVault();
    } else {
        alert("Failed to save credentials locally.");
    }
}

async function deleteVaultItem(service) {
    if (!confirm(`Are you sure you want to delete credentials for ${service}?`)) return;
    if (!window.pywebview) return;
    const ok = await window.pywebview.api.delete_vault(service);
    if (ok) {
        loadVault();
    } else {
        alert("Failed to delete credentials.");
    }
}

async function loadActivityDashboard() {
    if (!window.pywebview) return;
    try {
        const statsStr = await window.pywebview.api.proxy_get_dashboard_stats();
        const stats = JSON.parse(statsStr);
        document.getElementById('statTotalMessages').textContent = stats.total_messages.toLocaleString();
        document.getElementById('statHoursSaved').textContent = stats.hours_saved.toLocaleString();
        
        // Load Favorites
        const favStr = await window.pywebview.api.proxy_get_favorites();
        const favorites = JSON.parse(favStr);
        const favList = document.getElementById('favoritesList');
        favList.innerHTML = '';
        if (favorites.length === 0) {
            favList.innerHTML = '<p style="color: #9ca3af; font-size: 13px;">No favorites saved yet. Click the heart icon on any message to save it here!</p>';
        } else {
            favorites.forEach(f => {
                const item = document.createElement('div');
                item.className = 'favorite-item';
                item.style.background = 'rgba(255,255,255,0.05)';
                item.style.padding = '10px';
                item.style.borderRadius = '8px';
                item.style.display = 'flex';
                item.style.gap = '10px';
                item.innerHTML = `
                    <div style="flex:1;">
                        <input type="text" id="fav-input-${f.id}" value="${f.text.replace(/"/g, '&quot;')}" style="width:100%; background:transparent; border:none; color:var(--text-color); font-size:13px;" readonly>
                    </div>
                    <div style="display:flex; gap:5px;">
                        <button onclick="editFavorite('${f.id}')" id="edit-btn-${f.id}" style="background:var(--accent-color); color:#000; border:none; padding:4px 8px; border-radius:4px; font-size:12px; cursor:pointer;">Edit</button>
                        <button onclick="removeFavorite('${f.id}')" style="background:#ef4444; color:white; border:none; padding:4px 8px; border-radius:4px; font-size:12px; cursor:pointer;">Delete</button>
                    </div>
                `;
                favList.appendChild(item);
            });
        }
        
        // Load Gallery
        const galStr = await window.pywebview.api.proxy_get_uploaded_images();
        const gallery = JSON.parse(galStr);
        const galList = document.getElementById('galleryList');
        galList.innerHTML = '';
        if (gallery.length === 0) {
            galList.innerHTML = '<p style="color: #9ca3af; font-size: 13px; grid-column: 1 / -1;">No images uploaded yet.</p>';
        } else {
            gallery.forEach(g => {
                const img = document.createElement('img');
                img.src = "file:///" + g;
                img.style.width = '100%';
                img.style.height = '100px';
                img.style.objectFit = 'cover';
                img.style.borderRadius = '8px';
                img.style.border = '1px solid var(--border-color)';
                img.onclick = () => window.open(img.src);
                img.style.cursor = 'pointer';
                galList.appendChild(img);
            });
        }
        
        // Load Recycle Bin
        const binStr = await window.pywebview.api.proxy_get_deleted_items();
        const bin = JSON.parse(binStr);
        const binList = document.getElementById('recycleBinList');
        binList.innerHTML = '';
        
        const sessions = Object.keys(bin.sessions);
        if (sessions.length === 0 && bin.messages.length === 0) {
            binList.innerHTML = '<p style="color: #9ca3af; font-size: 13px;">The recycle bin is empty.</p>';
        } else {
            sessions.forEach(sid => {
                const s = bin.sessions[sid];
                const div = document.createElement('div');
                div.style.display = 'flex';
                div.style.justifyContent = 'space-between';
                div.style.alignItems = 'center';
                div.style.padding = '10px';
                div.style.background = 'rgba(255,255,255,0.05)';
                div.style.borderRadius = '6px';
                div.innerHTML = `
                    <div>
                        <div style="font-size: 13px; font-weight: bold;">[Chat] ${s.title || 'Unknown'}</div>
                        <div style="font-size: 11px; color: #9ca3af;">Deleted: ${new Date(s.deleted_at).toLocaleString()}</div>
                    </div>
                    <button onclick="restoreItem('session', '${sid}')" style="background:#10b981; color:white; border:none; padding:4px 8px; border-radius:4px; font-size:12px; cursor:pointer;">Restore</button>
                `;
                binList.appendChild(div);
            });
            
            bin.messages.forEach(m => {
                const div = document.createElement('div');
                div.style.display = 'flex';
                div.style.justifyContent = 'space-between';
                div.style.alignItems = 'center';
                div.style.padding = '10px';
                div.style.background = 'rgba(255,255,255,0.05)';
                div.style.borderRadius = '6px';
                div.innerHTML = `
                    <div style="flex: 1; padding-right: 15px; overflow: hidden;">
                        <div style="font-size: 13px; font-weight: bold; white-space: nowrap; text-overflow: ellipsis; overflow: hidden;">[Message] ${m.data.content}</div>
                        <div style="font-size: 11px; color: #9ca3af;">Deleted: ${new Date(m.data.deleted_at).toLocaleString()}</div>
                    </div>
                    <button onclick="restoreItem('message', '${m.id}')" style="background:#10b981; color:white; border:none; padding:4px 8px; border-radius:4px; font-size:12px; cursor:pointer;">Restore</button>
                `;
                binList.appendChild(div);
            });
        }
    } catch(e) {
        console.error("Failed to load activity dashboard", e);
    }
}

async function editFavorite(id) {
    const input = document.getElementById(`fav-input-${id}`);
    const btn = document.getElementById(`edit-btn-${id}`);
    if (input.readOnly) {
        input.readOnly = false;
        input.style.background = 'var(--input-bg)';
        input.style.border = '1px solid var(--border-color)';
        input.style.padding = '4px';
        input.focus();
        btn.textContent = 'Save';
        btn.style.background = '#10b981';
        btn.style.color = 'white';
    } else {
        if (!window.pywebview) return;
        const ok = await window.pywebview.api.proxy_update_favorite(id, input.value);
        if (ok) loadActivityDashboard();
    }
}

async function removeFavorite(id) {
    if(!confirm("Delete this favorite?")) return;
    if (!window.pywebview) return;
    await window.pywebview.api.proxy_delete_favorite(id);
    loadActivityDashboard();
}

async function restoreItem(type, id) {
    if (!window.pywebview) return;
    const ok = await window.pywebview.api.proxy_restore_item(type, id);
    if(ok) {
        alert("Item restored successfully.");
        loadActivityDashboard();
        if(window.pywebview) window.pywebview.api.proxy_update_sidebar();
    }
}

async function emptyRecycleBin() {
    if(!confirm("Are you sure you want to permanently delete all items in the recycle bin?")) return;
    if (!window.pywebview) return;
    await window.pywebview.api.proxy_empty_bin();
    loadActivityDashboard();
}

function loadPersonalizedGreeting() {
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.get_onboarding().then(data => {
            if (data && data.name) {
                const titleEl = document.getElementById('greetingTitleText');
                if (titleEl) {
                    titleEl.innerHTML = `Let's jump in, <span class="text-primary font-bold">${data.name}</span>`;
                }
            }
        }).catch(err => console.error("Greeting loading failed", err));
    }
}

function clickSuggestion(prompt) {
    const input = document.getElementById('chatInput');
    if (input) {
        input.value = prompt;
        input.focus();
        input.style.height = 'auto';
        input.style.height = input.scrollHeight + 'px';
        handleInput({target: input});
    }
}

function syncGitHubRepo() {
    const repo = document.getElementById('githubTargetRepo').value;
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.proxy_set_github_repo(repo).then(ok => {
            if (ok) {
                alert("GitHub Watcher target repository updated to " + repo);
            }
        });
    } else {
        alert("Mock: Synced GitHub Watcher target to " + repo);
    }
}

window.appendTerminalLog = function(text) {
    const term = document.getElementById('termOut');
    if(!term) return;
    const div = document.createElement('div');
    div.className = 'term-line text-[#8b949e] whitespace-pre-wrap';
    div.textContent = text;
    term.appendChild(div);
    term.scrollTop = term.scrollHeight;
};
