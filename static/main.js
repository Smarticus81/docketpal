/**
 * DocketVoice - Frontend Logic
 * Official OpenAI Realtime API WebRTC implementation
 */

// State
let peerConnection = null;
let dataChannel = null;
let audioStream = null;
let isActive = false;
let tokenInfo = null;

// DOM Elements
const connectBtn = document.getElementById('connectBtn');
const pauseBtn = document.getElementById('pauseBtn');
const endBtn = document.getElementById('endBtn');
const statusText = document.getElementById('statusText');
const conversation = document.getElementById('conversation');
const progressNumber = document.getElementById('progressNumber');
const formsList = document.getElementById('formsList');
const uploadZone = document.getElementById('uploadZone');
const fileInput = document.getElementById('fileInput');
const uploadedFiles = document.getElementById('uploadedFiles');
const documentsSection = document.getElementById('documentsSection');
const documentsList = document.getElementById('documentsList');

// Event Listeners
connectBtn.addEventListener('click', startSession);
pauseBtn.addEventListener('click', pauseSession);
endBtn.addEventListener('click', endSession);
uploadZone.addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', handleFileUpload);

// Drag and drop
uploadZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadZone.style.borderColor = '#a8a29e';
});

uploadZone.addEventListener('dragleave', () => {
    uploadZone.style.borderColor = '#d6d3d1';
});

uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadZone.style.borderColor = '#d6d3d1';
    handleFiles(e.dataTransfer.files);
});

/**
 * Start session - Official OpenAI Realtime API WebRTC flow
 */
async function startSession() {
    try {
        addMessage('system', 'Connecting...');

        // Step 1: Get ephemeral token from our server
        const tokenResponse = await fetch('/api/token');
        
        if (!tokenResponse.ok) {
            const errorData = await tokenResponse.json().catch(() => ({ error: 'Unknown error' }));
            throw new Error(`Token request failed: ${errorData.error || tokenResponse.statusText}`);
        }
        
        const tokenData = await tokenResponse.json();
        const EPHEMERAL_KEY = tokenData.value;

        // Preserve token metadata for session context
        tokenInfo = {
            instructions: tokenData.instructions || '',
            tools: tokenData.tools || [],
            context: tokenData.context || null,
            model: tokenData.model || null,
            voice: tokenData.voice || null,
        };

        if (!EPHEMERAL_KEY) {
            throw new Error('Failed to get ephemeral token');
        }

        addMessage('system', 'Token received. Setting up audio...');

        // Step 2: Request microphone access
        audioStream = await navigator.mediaDevices.getUserMedia({
            audio: {
                echoCancellation: true,
                noiseSuppression: true,
                sampleRate: 24000
            }
        });

        // Step 3: Create peer connection with proper configuration
        peerConnection = new RTCPeerConnection({
            iceServers: [{ urls: 'stun:stun.l.google.com:19302' }]
        });

        // Step 4: Set up to play remote audio from the model
        const remoteAudio = new Audio();
        remoteAudio.autoplay = true;
        peerConnection.ontrack = (event) => {
            console.log('Received remote audio track');
            remoteAudio.srcObject = event.streams[0];
        };

        // Step 5: Add local audio track for microphone input
        audioStream.getTracks().forEach(track => {
            peerConnection.addTrack(track, audioStream);
        });

        // Step 6: Set up data channel for sending and receiving events
        // Create data channel before creating offer (required for proper SDP negotiation)
        dataChannel = peerConnection.createDataChannel('oai-events', {
            ordered: true
        });

        dataChannel.onopen = () => {
            console.log('Data channel opened');

            // Immediately update session with instructions, tools, and metadata
            try {
                const sessionUpdate = {
                    type: 'session.update',
                    session: {
                        type: 'realtime',  // Required by Realtime API
                        instructions: tokenInfo?.instructions || '',
                        tools: tokenInfo?.tools || [],
                        metadata: tokenInfo?.context ? {
                            case_id: tokenInfo.context.case_id || undefined,
                            environment: tokenInfo.context.environment || undefined
                        } : undefined
                    }
                };
                dataChannel.send(JSON.stringify(sessionUpdate));
                console.log('Session context sent');
            } catch (e) {
                console.warn('Failed to send session context:', e);
            }

            addMessage('system', 'Connected. Speak naturally.');
            updateStatus('Listening...');
        };

        dataChannel.onmessage = (event) => {
            handleRealtimeEvent(JSON.parse(event.data));
        };

        dataChannel.onerror = (error) => {
            console.error('Data channel error:', error);
        };

        // Step 7: Create offer with proper constraints for audio
        const offer = await peerConnection.createOffer({
            offerToReceiveAudio: true,
            offerToReceiveVideo: false
        });
        await peerConnection.setLocalDescription(offer);

        // Wait for ICE candidates to be gathered
        await new Promise((resolve) => {
            if (peerConnection.iceGatheringState === 'complete') {
                resolve();
            } else {
                const checkState = () => {
                    if (peerConnection.iceGatheringState === 'complete') {
                        peerConnection.removeEventListener('icegatheringstatechange', checkState);
                        resolve();
                    }
                };
                peerConnection.addEventListener('icegatheringstatechange', checkState);
                // Timeout after 2 seconds
                setTimeout(() => {
                    peerConnection.removeEventListener('icegatheringstatechange', checkState);
                    resolve();
                }, 2000);
            }
        });

        // Step 8: Post SDP directly to OpenAI Realtime API with ephemeral token
        // According to OpenAI docs, POST to /v1/realtime/calls with ephemeral token
        // Model is already specified when creating the ephemeral token, no need in URL
        const realtimeUrl = 'https://api.openai.com/v1/realtime/calls';
        
        // Get the current SDP (may have been updated with ICE candidates)
        const currentSdp = peerConnection.localDescription.sdp;
        
        console.log('Posting SDP to OpenAI Realtime API');
        console.log('Model:', tokenInfo?.model || 'gpt-realtime');
        console.log('SDP length:', currentSdp.length);
        
        // Post SDP offer to OpenAI Realtime API with ephemeral token
        // This matches the official documentation pattern
        const sdpResponse = await fetch(realtimeUrl, {
            method: 'POST',
            body: currentSdp,
            headers: {
                'Authorization': `Bearer ${EPHEMERAL_KEY}`,
                'Content-Type': 'application/sdp'
            }
        });

        if (!sdpResponse.ok) {
            const errorText = await sdpResponse.text();
            const responseHeaders = Object.fromEntries(sdpResponse.headers.entries());
            
            console.error('OpenAI API error response:', {
                status: sdpResponse.status,
                statusText: sdpResponse.statusText,
                url: realtimeUrl,
                headers: responseHeaders,
                body: errorText,
                sdpLength: currentSdp.length,
                sdpFirstLines: currentSdp.split('\n').slice(0, 10).join('\n')
            });
            
            // Try to parse error for better message
            let errorMessage = errorText;
            try {
                const errorJson = JSON.parse(errorText);
                if (errorJson.error) {
                    errorMessage = errorJson.error.message || JSON.stringify(errorJson.error);
                }
            } catch (e) {
                // Keep original error text if not JSON
            }
            
            throw new Error(`OpenAI API error: ${sdpResponse.status} - ${errorMessage || 'Unknown error'}`);
        }

        const answerSdp = await sdpResponse.text();

        // Step 9: Set remote description
        const answer = {
            type: 'answer',
            sdp: answerSdp
        };

        await peerConnection.setRemoteDescription(answer);

        // Update UI
        connectBtn.disabled = true;
        pauseBtn.disabled = false;
        endBtn.disabled = false;
        isActive = true;

        // Start polling case status
        startStatusPolling();

    } catch (error) {
        console.error('Session failed:', error);
        addMessage('system', `Connection failed: ${error.message}`);
        updateStatus('Ready when you are');
    }
}

/**
 * Pause session
 */
function pauseSession() {
    if (isActive) {
        if (audioStream) {
            audioStream.getTracks().forEach(track => track.enabled = false);
        }
        pauseBtn.textContent = 'Resume';
        updateStatus('Paused');
        isActive = false;
    } else {
        if (audioStream) {
            audioStream.getTracks().forEach(track => track.enabled = true);
        }
        pauseBtn.textContent = 'Pause';
        updateStatus('Listening...');
        isActive = true;
    }
}

/**
 * End session
 */
function endSession() {
    if (peerConnection) {
        peerConnection.close();
        peerConnection = null;
    }

    if (dataChannel) {
        dataChannel.close();
        dataChannel = null;
    }

    if (audioStream) {
        audioStream.getTracks().forEach(track => track.stop());
        audioStream = null;
    }

    connectBtn.disabled = false;
    pauseBtn.disabled = true;
    pauseBtn.textContent = 'Pause';
    endBtn.disabled = true;
    isActive = false;

    addMessage('system', 'Session ended.');
    updateStatus('Ready when you are');

    stopStatusPolling();
}

/**
 * Handle Realtime events from data channel
 */
function handleRealtimeEvent(event) {
    const type = event.type;

    // Handle errors
    if (type === 'error') {
        console.error('Realtime API error:', event.error);
        const errorMsg = event.error?.message || event.error?.code || 'Unknown error';
        addMessage('system', `Error: ${errorMsg}`);
        return;
    }

    // Handle output audio transcript deltas (assistant speaking)
    if (type === 'response.output_audio_transcript.delta') {
        updateOrAddMessage('assistant', event.delta, event.response_id);
    }
    // Handle completed output transcripts
    else if (type === 'response.output_audio_transcript.done') {
        // Transcript is complete, message should already be displayed
        console.log('Assistant transcript complete');
    }
    // Handle input audio transcription (user speaking)
    else if (type === 'conversation.item.input_audio_transcription.completed') {
        if (event.transcript) {
            addMessage('user', event.transcript);
        }
    }
    // Handle function/tool calls
    else if (type === 'response.function_call_arguments.done') {
        const responseId = event.response_id;
        const toolName = event.name;
        const arguments_ = JSON.parse(event.arguments);
        handleToolCall(toolName, arguments_, responseId);
    }
    // Handle function call output
    else if (type === 'response.function_call_output.done') {
        console.log('Function call output received:', event.output);
    }
    // Log other important events for debugging
    else if (type === 'session.created') {
        console.log('Session created successfully');
    }
    else if (type === 'response.created') {
        console.log('Response created:', event.response_id);
    }
    else if (type === 'response.done') {
        console.log('Response completed');
    }
}

/**
 * Handle tool calls
 */
async function handleToolCall(toolName, parameters, responseId) {
    try {
        console.log('Handling tool call:', toolName, parameters);
        
        const response = await fetch('/api/tool-call', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                tool_name: toolName,
                parameters: parameters
            })
        });

        const result = await response.json();

        // Send tool result back to Realtime API via data channel
        if (dataChannel && dataChannel.readyState === 'open' && responseId) {
            const functionCallOutput = {
                type: 'response.function_call_output.create',
                response_id: responseId,
                output: JSON.stringify(result)
            };
            dataChannel.send(JSON.stringify(functionCallOutput));
            console.log('Tool result sent to Realtime API');
        }

        // Update UI based on tool result
        if (toolName === 'get_case_status') {
            updateProgress(result);
        }
        else if (toolName === 'generate_bankruptcy_documents') {
            showDocuments(result.files);
        }

    } catch (error) {
        console.error('Tool call failed:', error);
        
        // Send error back to Realtime API
        if (dataChannel && dataChannel.readyState === 'open' && responseId) {
            const errorOutput = {
                type: 'response.function_call_output.create',
                response_id: responseId,
                output: JSON.stringify({ error: error.message })
            };
            dataChannel.send(JSON.stringify(errorOutput));
        }
    }
}

/**
 * Add message to conversation
 */
function addMessage(from, text, id = null) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message message-${from}`;
    if (id) messageDiv.dataset.id = id;

    const fromDiv = document.createElement('div');
    fromDiv.className = 'message-from';
    fromDiv.textContent = from === 'assistant' ? 'DocketVoice' : from === 'user' ? 'You' : 'System';

    const textDiv = document.createElement('div');
    textDiv.className = 'message-text';
    textDiv.textContent = text;

    messageDiv.appendChild(fromDiv);
    messageDiv.appendChild(textDiv);

    conversation.appendChild(messageDiv);
    conversation.scrollTop = conversation.scrollHeight;
}

/**
 * Update or add message (for streaming)
 */
function updateOrAddMessage(from, text, id) {
    let messageDiv = conversation.querySelector(`[data-id="${id}"]`);

    if (!messageDiv) {
        addMessage(from, text, id);
    } else {
        const textDiv = messageDiv.querySelector('.message-text');
        textDiv.textContent += text;
        conversation.scrollTop = conversation.scrollHeight;
    }
}

/**
 * Update status text
 */
function updateStatus(text) {
    statusText.textContent = text;
}

/**
 * Handle file upload
 */
async function handleFileUpload(event) {
    handleFiles(event.target.files);
}

/**
 * Handle files
 */
async function handleFiles(files) {
    for (const file of files) {
        const fileDiv = document.createElement('div');
        fileDiv.className = 'uploaded-file';

        const nameSpan = document.createElement('span');
        nameSpan.className = 'file-name';
        nameSpan.textContent = file.name;

        const stateSpan = document.createElement('span');
        stateSpan.className = 'file-state';
        stateSpan.textContent = 'Processing...';

        fileDiv.appendChild(nameSpan);
        fileDiv.appendChild(stateSpan);
        uploadedFiles.appendChild(fileDiv);

        try {
            const formData = new FormData();
            formData.append('file', file);

            const response = await fetch('/api/upload-document', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (response.ok) {
                stateSpan.textContent = 'Added';
                if (result.case_status) {
                    updateProgress(result.case_status);
                }
            } else {
                stateSpan.textContent = 'Failed';
            }

        } catch (error) {
            console.error('Upload failed:', error);
            stateSpan.textContent = 'Error';
        }
    }
}

/**
 * Update progress display
 */
function updateProgress(status) {
    if (!status || !status.completion) {
        progressNumber.textContent = '0%';
        return;
    }

    const completion = status.completion;

    progressNumber.textContent = `${Math.round(completion.overall_percentage || 0)}%`;

    const forms = completion.forms || {};
    const formItems = formsList.querySelectorAll('.form-item');

    let index = 0;
    for (const [formId, formInfo] of Object.entries(forms)) {
        if (formItems[index]) {
            const statusSpan = formItems[index].querySelector('.form-status');
            statusSpan.textContent = `${Math.round(formInfo.percentage || 0)}%`;

            if (formInfo.percentage >= 100) {
                statusSpan.classList.add('done');
            }
        }
        index++;
    }
}

/**
 * Show generated documents
 */
function showDocuments(files) {
    documentsSection.style.display = 'block';
    documentsList.innerHTML = '';

    files.forEach(filename => {
        const link = document.createElement('a');
        link.href = `/generated_documents/${filename}`;
        link.className = 'document-link';
        link.textContent = filename.replace(/_/g, ' ').replace('.pdf', '');
        link.download = filename;

        documentsList.appendChild(link);
    });

    addMessage('system', 'Your documents are ready.');
}

/**
 * Poll case status
 */
let pollingInterval = null;

function startStatusPolling() {
    pollingInterval = setInterval(async () => {
        try {
            const response = await fetch('/api/case-status');
            if (!response.ok) {
                throw new Error(`Status check failed: ${response.statusText}`);
            }
            const status = await response.json();
            updateProgress(status);
        } catch (error) {
            console.error('Polling failed:', error);
        }
    }, 5000);
}

function stopStatusPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
}

/**
 * Initialize
 */
window.addEventListener('load', () => {
    console.log('DocketVoice initialized');

    fetch('/api/case-status')
        .then(res => {
            if (!res.ok) {
                throw new Error(`Status check failed: ${res.statusText}`);
            }
            return res.json();
        })
        .then(status => updateProgress(status))
        .catch(err => console.error('Initial status check failed:', err));
});
