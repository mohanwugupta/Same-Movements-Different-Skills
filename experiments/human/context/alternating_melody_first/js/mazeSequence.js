import {config as cfg} from './config.js';
import * as stim from './stimuli.js';
import * as helper from './helper.js';
import * as id from './id.js';


 function createSequenceLoopA() {
        return {
            timeline: [
                {
                    timeline: [

                        // Keypress trial
                        {
                            type: jsPsychCanvasKeyboardResponse,
                            canvas_size: [600, 800],
                            stimulus: function (c) {
                                const ctx = c.getContext('2d');
                                const image = helper.preloadedSequenceImagesA[stim.stimuliMazeSequenceA[cfg.currentIndex].image];
                                ctx.clearRect(0, 0, c.width, c.height);
                                ctx.drawImage(image, 0, 0, 800, 600);
                            },
                            choices: "ALL_KEYS",
                            prompt: function () {
                                return helper.trialPromptMaze;
                            },
                            data: function () {
                                return {
                                    correct_response: stim.stimuliMazeSequenceA[cfg.currentIndex].key.toString(),
                                    stimulus_index: cfg.currentIndex,
                                    stimulus_image: stim.stimuliMazeSequenceA[cfg.currentIndex].image,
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
                                    console.log("Correct response. Interstimulus will show next.");
                                    // Do not change currentIndex here – it will advance after interstimulus
                                } else {
                                    data.correct = false;
                                    console.log("Incorrect response! Restarting sequence.");
                                    cfg.currentIndex = -1; // Will become 0 after next interstimulus
                                }
                            }
                        },
                        // Interstimulus image (only shown if currentIndex >= 0)
                        {
                            type: jsPsychCanvasKeyboardResponse,
                            canvas_size: [600, 800],
                            stimulus: function (c) {
                                const ctx = c.getContext('2d');
                                ctx.clearRect(0, 0, c.width, c.height);
                                if (cfg.currentIndex >= 0) {
                                    const image = helper.preloadedSequenceImagesA[stim.stimuliMazeSequenceA[cfg.currentIndex].image];
                                    ctx.drawImage(image, 0, 0, 800, 600);
                                }
                            },
                            choices: "NO_KEYS",
                            trial_duration: cfg.isiDuration,
                            prompt: function () {
                                return helper.trialPromptMaze;
                            },
                            data: {
                                trialType: "interstimulus_display"
                            },
                            on_finish: function () {
                                cfg.currentIndex++; // Advance to next image, or -1 → 0 on reset
                            }
                        },

                    ]
                }
            ],
            loop_function: function () {
                console.log(`Loop Counter: ${cfg.loopCounter}, Current Index: ${cfg.currentIndex}`);

                if (cfg.currentIndex >= stim.stimuliMazeSequenceA.length - 1) {
                    cfg.currentIndex = 0;
                    cfg.loopCounter++;
                    return false; // End this sequence
                }

                return true; // Continue loop
            }
        };
    }

    const finalSequenceImageTrialA = {
        type: jsPsychCanvasKeyboardResponse,
        canvas_size: [600, 800],
        prompt: function () {
            return helper.trialPromptMaze;
        },
        stimulus: function (c) {
            const ctx = c.getContext('2d');
            const finalImage = helper.preloadedSequenceImagesA[stim.stimuliMazeSequenceA[stim.stimuliMazeSequenceA.length - 1].image];
            ctx.clearRect(0, 0, c.width, c.height);
            ctx.drawImage(finalImage, 0, 0, 800, 600);
        },
        choices: "NO_KEYS", // Disable key responses
        trial_duration: 300, // Show for 300ms
        on_finish: function () {
            console.log("Final sequence image displayed.");
        },
    };

    const trialLoopTrainingMazeA = {
        timeline: [
            createSequenceLoopA(), // Main sequence loop
            finalSequenceImageTrialA, // Final image display after each sequence
        ],
        repetitions: cfg.trainingSequences, // Number of sequences
        data: {
            keyLabel: cfg.responseMapA,
            trialType: "Maze Training",
            counterBalance: id.condition_number,
            ID: id.tvid
        },
        on_timeline_start: function () {
            cfg.currentIndex = 0; // Reset index
            cfg.loopCounter = 0; // Reset counter
        }
    };

     
        const testWarmupMazeA = {
        timeline: [
            createSequenceLoopA(), // Main sequence loop
            finalSequenceImageTrialA, // Final image display after each sequence
        ],
        repetitions: cfg.warmupTestTrials, // Number of sequences
        data: {
            keyLabel: cfg.responseMapA,
            trialType: "Maze Test Warmup",
            counterBalance: id.condition_number
        },
        on_timeline_start: function () {
            cfg.currentIndex = 0; // Reset index
            cfg.loopCounter = 0; // Reset counter
        }
    };

    export {
        createSequenceLoopA,
        finalSequenceImageTrialA,
        trialLoopTrainingMazeA,
        testWarmupMazeA
    };  
