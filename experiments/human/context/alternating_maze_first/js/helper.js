
import {config as cfg} from './config.js';
import * as stim from './stimuli.js';

// Function to create dynamic prompt text
function getTrialPromptMelody(task, hand, keys, color) {
    // Assign blue for mazeA, red for mazeB
    return `<strong style="color: ${color};">Please play the melody as quickly as possible with your ${hand.toUpperCase()} HAND using keys ${keys.join(', ').toUpperCase()}.</strong>`;
}

function getTrialPromptMaze(task, hand, keys, color) {
    // Assign blue for mazeA, red for mazeB
    return `<strong style="color: ${color};">Please solve the maze as quickly as possible with your ${hand.toUpperCase()} HAND using keys ${keys.join(', ').toUpperCase()}.</strong>`;
}

// Assign prompts dynamically
const trialPromptMelody = getTrialPromptMelody("melodyA", cfg.handForTaskA, cfg.responseMapA, cfg.colorForTaskA);
const trialPromptMaze = getTrialPromptMaze("mazeA", cfg.handForTaskA, cfg.responseMapA, cfg.colorForTaskA);

const preloadMelodyA = {};
stim.stimuliMelodySequenceA.forEach((mapping) => {
    const img = new Image();
    img.src = mapping.image;
    preloadMelodyA[mapping.image] = img;
});

const preloadMelodyAWarmup = {};
stim.exampleMelodySequenceA.forEach((mapping) => {
    const img = new Image();
    img.src = mapping.image;
    preloadMelodyAWarmup[mapping.image] = img;
});

const preloadedSequenceImagesA = {};
stim.stimuliMazeSequenceA.forEach((stimulus) => {
    const img = new Image();
    img.src = stimulus.image;
    preloadedSequenceImagesA[stimulus.image] = img; // Store the image for quick access
});

const preloadedWarmupImagesA = {};
stim.exampleMazeSequenceA.forEach((stimulus) => {
    const img = new Image();
    img.src = stimulus.image;
    preloadedWarmupImagesA[stimulus.image] = img; // Store the image for quick access
});

// Preload audio files function
function preloadAudio(audioPaths) {
    Object.keys(audioPaths).forEach(key => {
        cfg.audioCache[key] = new Audio(audioPaths[key]);
    });
}

// Preload the melodies
preloadAudio(stim.notePaths1);

// Function to play a sound using the preloaded audio
function playSoundForKey(key) {
    if (cfg.audioCache[key]) {
        cfg.audioCache[key].currentTime = 0; // Reset playback position
        cfg.audioCache[key].play();
    }
}

const preloadAudioStep = {
    type: jsPsychPreload,
    auto_preload: false, // Disable automatic detection
    preload_function: () => {
        preloadAudio(stim.notePaths1);
    }
};


// Collect all audio URLs for preloading
const audioFilesA = Object.values(stim.notePaths1);
let melodyA = stim.notePaths1;

export {
    trialPromptMaze,
    trialPromptMelody,
    preloadMelodyA,
    preloadMelodyAWarmup,
    preloadedSequenceImagesA,
    preloadedWarmupImagesA,
    preloadAudio,
    playSoundForKey,
    preloadAudioStep,
    audioFilesA,
    melodyA
};