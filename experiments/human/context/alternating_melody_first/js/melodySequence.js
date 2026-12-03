import {config as cfg} from './config.js';
import * as stim from './stimuli.js';
import * as helper from './helper.js';
import * as id from './id.js';

 function createSequenceLoopMelodyA(numSequences) {
        return {
            timeline: [
                // White flash trial (conditional)
                {
                    timeline: [
                        {
                            type: jsPsychCanvasKeyboardResponse,
                            canvas_size: [600, 800],
                            stimulus: function (c) {
                                const ctx = c.getContext('2d');
                                ctx.fillStyle = 'white';
                                ctx.fillRect(0, 0, c.width, c.height);
                            },
                            choices: "NO_KEYS",
                            trial_duration: 150,
                        }
                    ],
                    conditional_function: function () {
                        const last = jsPsych.data.get().last(1).values()[0];
                        return last && last.correct === false;
                    }
                },
                {
                    type: jsPsychCanvasKeyboardResponse,
                    canvas_size: [600, 800],
                    stimulus: function (c) {
                        const ctx = c.getContext('2d');
                        const currentImage = helper.preloadMelodyA[stim.stimuliMelodySequenceA[cfg.currentIndex].image];
                        ctx.clearRect(0, 0, c.width, c.height);
                        ctx.drawImage(currentImage, 0, 200, 800, 200);
                    },
                    choices: "ALL_KEYS",
                    prompt: helper.trialPromptMelody,
                    data: function () {
                        return {
                            correct_response: stim.stimuliMelodySequenceA[cfg.currentIndex].key.toString(),
                            stimulus_index: cfg.currentIndex,
                            stimulus_image: stim.stimuliMelodySequenceA[cfg.currentIndex].image,
                            keypressNumber: cfg.currentIndex,
                            sequenceNumber: cfg.loopCounter,
                            hand_used: cfg.handForTaskA,
                            key_mapping: cfg.responseMapA,
                            ID: id.tvid
                        };
                    },
                    on_finish: function (data) {
                        console.log("User Response:", data.response);
                        console.log("Correct Response:", data.correct_response);

                        // play keypress audio
                        helper.playSoundForKey(data.response);

                        // Check if the response matches the correct key
                        if (data.response === data.correct_response) {
                            data.correct = true;
                            cfg.currentIndex++;
                            console.log("Correct response! Advancing to next index:", cfg.currentIndex);
                        } else {
                            data.correct = false;
                            cfg.currentIndex = 0;
                            console.log("Incorrect response! Restarting sequence.");
                        }
                    },
                },
            ],
            loop_function: function () {
                console.log(`Loop Counter: ${cfg.loopCounter}, Current Index: ${cfg.currentIndex}`);

                if (cfg.currentIndex >= stim.stimuliMelodySequenceA.length) {
                    cfg.loopCounter++;
                    cfg.currentIndex = 0;
                    console.log(`Loop ${cfg.loopCounter} completed.`);
                }

                return cfg.loopCounter < numSequences; // Now uses function parameter
            },
        };
    }

    const trialLoopTrainingMelodyA = {
        timeline: [createSequenceLoopMelodyA(cfg.trainingSequences)], // N-back first, then melody    
        data: function () {
            return {
                trialNumber: cfg.trialNumber,
                trialType: "Melody Training",
                counterBalance: cfg.condition_number,
                keyLabel: cfg.responseMapA,
                ID: id.tvid
            };
        },
        on_timeline_start: function () {
            cfg.currentIndex = 0; // Reset index
            cfg.loopCounter = 0; // Reset counter
        }
    };

    export {
        trialLoopTrainingMelodyA,
        createSequenceLoopMelodyA
    }