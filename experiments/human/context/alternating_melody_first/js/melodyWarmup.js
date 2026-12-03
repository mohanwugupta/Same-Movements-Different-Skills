import {config as cfg} from './config.js';
import * as helper from './helper.js';
import * as stim from './stimuli.js';

function createWarmupLoopMelodyA() {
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

                // Main response trial
                {
                    type: jsPsychCanvasKeyboardResponse,
                    canvas_size: [600, 800],
                    stimulus: function (c) {
                        const ctx = c.getContext('2d');
                        const currentImage = helper.preloadMelodyAWarmup[stim.exampleMelodySequenceA[cfg.currentIndex].image];
                        ctx.clearRect(0, 0, c.width, c.height);
                        ctx.drawImage(currentImage, 0, 200, 800, 200);
                    },
                    choices: "ALL_KEYS",
                    prompt: helper.trialPromptMelody,
                    data: function () {
                        return {
                            correct_response: stim.exampleMelodySequenceA[cfg.currentIndex].key.toString(),
                            stimulus_index: cfg.currentIndex,
                            stimulus_image: stim.exampleMelodySequenceA[cfg.currentIndex].image,
                            keypressNumber: cfg.currentIndex,
                            sequenceNumber: cfg.loopCounter,
                            hand_used: cfg.handForTaskA,
                            key_mapping: cfg.responseMapA
                        };
                    },
                    on_finish: function (data) {
                        data.previousIndex = cfg.currentIndex;

                        helper.playSoundForKey(data.response);

                        if (data.response === data.correct_response) {
                            data.correct = true;
                            cfg.currentIndex++;
                        } else {
                            data.correct = false;
                            cfg.currentIndex = 0;
                        }
                    }
                }
            ],
            loop_function: function () {
                if (cfg.currentIndex >= stim.exampleMelodySequenceA.length) {
                    cfg.loopCounter++;
                    cfg.currentIndex = 0;
                }
                return cfg.loopCounter < cfg.warmupTrainingSequences;
            }
        };
    }

     const warmUpLoopTrainingMelodyA = {
        timeline: [createWarmupLoopMelodyA()],
        repetitions: cfg.warmupTrainingSequences, // Number of reps
        data: {
            keyLabel: cfg.responseMapA,
            trialType: "warmup melodyA",
            trialNumber: cfg.trialNumber,
            counterBalance: cfg.condition_number,
        },
        on_timeline_start: function () {
            cfg.currentIndex = 0; // Reset index
            cfg.loopCounter = 0; // Reset counter
        },
        on_finish: (data) => {
            cfg.trialNumber++; // Increment trialNumber at the end of each trial
        }
    };

    export { createWarmupLoopMelodyA, warmUpLoopTrainingMelodyA};