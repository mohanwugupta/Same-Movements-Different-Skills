import { config as cfg } from './config.js';

let audioCheck1 =
{
    type: jsPsychHtmlKeyboardResponse,
    stimulus: `
         <p>In order to complete this experiment, you must use headphones or be in a quiet area where you can play sound outloud.</p>
        <p>Please listen to the following audio clip and type in the word you hear.</p>
        <audio id="audio-check" src="https://media.merriam-webster.com/audio/prons/en/us/mp3/d/doctor01.mp3" controls></audio>
        <br><br>
        <input type="text" id="audio-response" placeholder="Type the word here" style="font-size: 16px;">
        <br><br>
        <button id="submit-button">Submit</button>
    `,
    choices: "NO_KEYS", // No key press responses; only use the button
    on_load: () => {
        document.getElementById("submit-button").addEventListener("click", function () {
            const response = document.getElementById("audio-response").value.trim().toLowerCase();
            if (response === cfg.audioCheckAnswer1.toLowerCase()) {
                jsPsych.finishTrial({ correct: true });
            } else {
                alert("Incorrect response. Please listen again and try to type the word you hear.");
                document.getElementById("audio-response").value = ""; // Clear input field
            }
        });
    },
    on_finish: function () {
        console.log("Clearing canvas and instructions.");
        const canvas = document.querySelector("canvas");
        if (canvas) {
            const ctx = canvas.getContext("2d");
            ctx.clearRect(0, 0, canvas.width, canvas.height);
        }
    },
};

let generalInstructions = {
    type: jsPsychInstructions,
    pages: [
        `
        <p>Welcome to the experiment!</p>
        <p>In this experiment, you will be performing two tasks: a melody task and a maze task.</p>
        <p>In the melody task, you will be learning to play a melody using your <strong>${cfg.handForTaskA.toUpperCase()} HAND</strong>.</p>
        <p>In the maze task, you will be navigating through a maze using the same hand.</p>
        <p>Both tasks will require you to use the same set of keys.</p>
        <p>We will describe the tasks in the next section and also have you practice them.</p>
        <p>Before we begin, please make sure you are in a quiet environment and/or wearing headphones.</p>
        <p>Click "Next" to continue.</p>
        `,
    ],
    show_clickable_nav: true,
    button_label_previous: "Back",
    button_label_next: "Next",
};


let instructionsMelody = {
    type: jsPsychInstructions,
    pages: [
        `
        <p>You are a famous pianist learning a new melody for an upcoming recital.</p>
        <p>Your task is to learn and play the melody as quickly and accurately as possible.</p>
        <p>You will use your <strong> ${cfg.handForTaskA.toUpperCase()} HAND</strong> for the melody.</p>
        `,

        `
    <div style="text-align: center; display: flex; flex-direction: column; align-items: center;">
            <img 
                src="simpleNotesSVGs/individualNotes/${JSON.stringify(cfg.responseMapA) === JSON.stringify(['a', 's', 'd', 'f']) ? "mappingA" : "mappingH"}.svg" 
                alt="Melody A Note Mapping" 
                style="max-width: 80%; max-height: 300px; margin-bottom: 10px; border: 1px solid #ccc; border-radius: 10px; box-shadow: 0px 4px 6px rgba(0,0,0,0.1);">
        </div>

        <p><You will use the following keys:</p>
        <ul>
            ${cfg.responseMapA.map((key, index) => `<li><strong style="color: ${cfg.colorForTaskA};">${key.toUpperCase()}</strong></li>`).join('')}
        </ul>
        <p>Each key is associated with a musical note, which you will hear when pressing the key.</p>
        <p>Your goal is to play the melody correctly, as quickly and accurately as possible.</p>
        `,
        `
        <p>Every time you press a key, you will hear the corresponding note.</p>
        <p>You will play these melodies MANY times.</p>

        `
    ],
    show_clickable_nav: true,
    button_label_previous: "Back",
    button_label_next: "Next",
};

let instructionsMaze = {
    type: jsPsychInstructions,
    pages: [
        `
        <p>You will use the following keys to navigate with your <strong style="color: blue;">${cfg.handForTaskA} HAND</strong>:</p>
        <ul style="text-align: left; display: inline-block;">
           <strong style="color: blue;">${cfg.responseMapA}</strong>
        </ul>
        `,

        `
        <p>You are Larry the dinosaur and you are making your way across the plains.</p>
        <p>Your task is to navigate past the obstacles as quickly and accurately as possible.</p>
        <p>You will navigate these obstacles MANY times.</p>

        `
    ],
    show_clickable_nav: true,
    button_label_previous: "Back",
    button_label_next: "Next",
};

let warmupInstructionsMelody = {
    type: jsPsychInstructions,
    pages: [
        `
        <p>You will now practice playing an example melody to make sure you understand this task. </p>
        <p>Please complete it as quickly and accurately as possible. </p>
        <p>You must correctly complete the melody once before advancing to the main experiment. </p>
        <p>If you input an incorrect keypress, the screen will briefly flash and then reset to start of the current sequence you are on. </p>
        `
    ],
    show_clickable_nav: true,
};

let warmupInstructionsMaze = {
    type: jsPsychInstructions,
    pages: [
        `
        <p>You will now practice playing an example maze to make sure you understand this task. </p>
        <p>Please complete it as quickly and accurately as possible. </p>
        <p>You must correctly complete the maze once before advancing to the main experiment. </p>
        <p>If you input an incorrect keypress, the screen will briefly flash and then reset to start of the current sequence you are on. </p>
        `
    ],
    show_clickable_nav: true,
};


// actual training sequence is swapped with "example" on purpose
let startExperimentInstructions = {
    type: jsPsychInstructions,
    pages: [
        `
        <p>The main experiment will now begin. </p>
        <p>Remember that these trials will last for 10 sequences each. </p>
        <p>You will do this MANY times. </p>
        `
    ],
    show_clickable_nav: true,
};

let audioCheck2 =
{
    type: jsPsychHtmlKeyboardResponse,
    stimulus: `
         <p>In order to complete this experiment, you must use headphones or be in a quiet area where you can play sound outloud.</p>
        <p>Please listen to the following audio clip and type in the word you hear.</p>
        <audio id="audio-check" src="https://media.merriam-webster.com/audio/prons/en/us/mp3/t/test0001.mp3" controls></audio>
        <br><br>
        <input type="text" id="audio-response" placeholder="Type the word here" style="font-size: 16px;">
        <br><br>
        <button id="submit-button">Submit</button>
    `,
    choices: "NO_KEYS", // No key press responses; only use the button
    on_load: () => {
        document.getElementById("submit-button").addEventListener("click", function () {
            const response = document.getElementById("audio-response").value.trim().toLowerCase();
            if (response === cfg.audioCheckAnswer2.toLowerCase()) {
                jsPsych.finishTrial({ correct: true });
            } else {
                alert("Incorrect response. Please listen again and try to type the word you hear.");
                document.getElementById("audio-response").value = ""; // Clear input field
            }
        });
    }
};

// addition
const additionExperimentInstructions = {
    type: jsPsychInstructions,
    pages: [
        `<p>You will now do addition problems for 15 minutes.</p>
       <p>Please start and take breaks as needed during this time.</p>`
    ],
    show_clickable_nav: true,
};

// test trial instructions
let testInstructions = [
    {
        type: jsPsychHtmlButtonResponse,
        stimulus: `
        <p> You will again perform melody tasks.</p >
                  <p> You will only have to type ${cfg.testSequences} sequences per trial.</p>
                  <p> Click "Next" to proceed. </p>`,
        choices: ['Next']
    },
    {
        type: jsPsychHtmlButtonResponse,
        stimulus: `
        <p> Before starting again, you will warmup by completing one sequence.
            The warmup trial will last 4 seconds and you must accurately complete one sequence
        in order to advance. </p > `,
        choices: ['Next']
    }
];

export {
    audioCheck1,
    generalInstructions,
    instructionsMelody,
    instructionsMaze,
    warmupInstructionsMelody,
    startExperimentInstructions,
    audioCheck2,
    testInstructions,
    warmupInstructionsMaze,
    additionExperimentInstructions
};
