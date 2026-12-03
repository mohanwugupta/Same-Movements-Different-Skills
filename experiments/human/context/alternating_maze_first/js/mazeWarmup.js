import * as stim from './stimuli.js';
import {config as cfg} from './config.js';
import * as helper from './helper.js';
import {condition_number} from './id.js'

function createWarmupLoopMazeA() {
    return {
        timeline: [
            {
                timeline: [

                    // Keypress trial (always shown)
                    {
                        type: jsPsychCanvasKeyboardResponse,
                        canvas_size: [600, 800],
                        stimulus: function (c) {
                            const ctx = c.getContext('2d');
                            const image = helper.preloadedWarmupImagesA[stim.exampleMazeSequenceA[cfg.currentIndex].image];
                            ctx.clearRect(0, 0, c.width, c.height);
                            ctx.drawImage(image, 0, 0, 800, 600);
                        },
                        choices: "ALL_KEYS",
                        prompt: function () {
                            return helper.trialPromptMaze;
                        },
                        data: function () {
                            return {
                                correct_response: stim.exampleMazeSequenceA[cfg.currentIndex].key.toString(),
                                stimulus_index: cfg.currentIndex,
                                stimulus_image: stim.exampleMazeSequenceA[cfg.currentIndex].image,
                                keypressNumber: cfg.currentIndex,
                                sequenceNumber: cfg.loopCounter,
                                hand_used: cfg.handForTaskA,
                                key_mapping: cfg.responseMapA
                            };
                        },
                        on_finish: function (data) {
                            console.log("User Response:", data.response);
                            console.log("Correct Response:", data.correct_response);

                            if (data.response === data.correct_response) {
                                data.correct = true;
                                cfg.currentIndex++;
                                console.log("Correct response! Advancing to next index:", cfg.currentIndex);
                            } else {
                                data.correct = false;
                                cfg.currentIndex = -1; //  because it increments in the next image on
                                console.log("Incorrect response! Restarting sequence.");
                            }
                        },
                    },

                    // Show 200ms image if not the first in the sequence
                    {
                        type: jsPsychCanvasKeyboardResponse,
                        canvas_size: [600, 800],
                        stimulus: function (c) {
                            const ctx = c.getContext('2d');
                            ctx.clearRect(0, 0, c.width, c.height);
                            if (cfg.currentIndex >= 0) {
                                const image = helper.preloadedWarmupImagesA[stim.exampleMazeSequenceA[cfg.currentIndex].image];
                                ctx.drawImage(image, 0, 0, 800, 600);
                            }
                            // Else, show nothing or a blank screen
                        },
                        choices: "NO_KEYS",
                        prompt: function () {
                            return helper.trialPromptMaze;
                        },
                        trial_duration: cfg.isiDuration,
                        data: {
                            trialType: "interstimulus_display"
                        },
                        on_finish: function () {
                            cfg.currentIndex++;
                        }
                    },
                ]
            }
        ],
        loop_function: function () {
            console.log(`Loop Counter: ${cfg.loopCounter}, Current Index: ${cfg.currentIndex}`);

            if (cfg.currentIndex >= stim.exampleMazeSequenceA.length - 1) {
                cfg.currentIndex = 0;
                cfg.loopCounter++;
                return false;
            }
            return true;
        }
    };
}

const finalImageWarmupTrialA = {
    type: jsPsychCanvasKeyboardResponse,
    canvas_size: [600, 800],
    prompt: function () {
        return helper.trialPromptMaze;
    },
    stimulus: function (c) {
        const ctx = c.getContext('2d');
        const finalImage = helper.preloadedWarmupImagesA[stim.exampleMazeSequenceA[stim.exampleMazeSequenceA.length - 1].image];
        ctx.clearRect(0, 0, c.width, c.height);
        ctx.drawImage(finalImage, 0, 0, 800, 600);
    },
    choices: "NO_KEYS", // Disable key responses
    trial_duration: cfg.isiDuration, // Show for 300ms
    data: {
        trialType: "final_warmup_image_display",
    },
    on_finish: function () {
        console.log("Final warmup image displayed.");
    },
};

const warmUpLoopTrainingMaze = {
        timeline: [createWarmupLoopMazeA(), finalImageWarmupTrialA],
        repetitions: cfg.warmupTrainingSequences, // Number of reps
        data: {
            keyLabel: cfg.responseMapA,
            trialType: "warmup MazeA",
            trialNumber: cfg.trialNumber,
            counterBalance: condition_number,
        },
        on_timeline_start: function () {
            cfg.currentIndex = 0; // Reset index
            cfg.loopCounter = 0; // Reset counter
        },
        on_finish: (data) => {
            cfg.trialNumber++; // Increment trialNumber at the end of each trial
        }
    };

   const warmUpLoopTrainingMazeA = {
        timeline: [createWarmupLoopMazeA(), finalImageWarmupTrialA],
        repetitions: cfg.warmupTrainingSequences, // Number of reps
        data: {
            keyLabel: cfg.responseMapA,
            trialType: "warmup MazeA",
            trialNumber: cfg.trialNumber,
            counterBalance: condition_number,
        },
        on_timeline_start: function () {
            cfg.currentIndex = 0; // Reset index
            cfg.loopCounter = 0; // Reset counter
        },
        on_finish: (data) => {
            cfg.trialNumber++; // Increment trialNumber at the end of each trial
        }
    };

export {
   warmUpLoopTrainingMazeA
};
