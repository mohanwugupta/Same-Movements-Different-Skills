
import {config as cfg} from './config.js';
import * as stim from './stimuli.js';

// Remap keys based on counterbalance condition
const randomizedTestTrialsA = stim.audioMappingA.map((item, index) => ({
    key: cfg.responseMapA[index], // Ensure correct remapped key is applied
    audio: item.audio
}));

const noteAudioLearningPhaseA = {
    type: jsPsychInstructions,
    pages: randomizedTestTrialsA.map((trial, index) => {
        return `
    <div style="text-align: center;">
        <p>The note corresponds to the <strong style="color: ${cfg.colorForTaskA};">
            ${trial.key.toUpperCase()}</strong> key.</p>
        <p>Please listen to each note carefully by pressing the play button.</p>
        <audio id="audio-check-${index + 1}" src="${trial.audio}" controls></audio>
    </div>
    `;

    }),
    show_clickable_nav: true, // Enable navigation buttons
    button_label_previous: "Back",
    button_label_next: "Next",
    on_load: function () {
        // Get the current page index
        const currentPage = jsPsych.getProgress().current_page;

        // Automatically play the corresponding sound
        const audioId = `audio-check-${currentPage + 1}`; // IDs are 1-based
        const audioElement = document.getElementById(audioId);
        if (audioElement) {
            audioElement.currentTime = 0; // Reset to the beginning
            audioElement.play().catch((error) => console.log(`Error auto-playing audio: ${error}`));
        }
    },
    on_finish: function () {
        console.log("Note audio learning phase completed.");
    },
};

export { noteAudioLearningPhaseA }