import {createSequenceLoopMelodyA} from './melodySequence.js';
import { createSequenceLoopA, finalSequenceImageTrialA} from './mazeSequence.js';
import {countdownTimer} from './timer.js';
import {config as cfg} from './config.js';
import {tvid, condition_number} from './id.js'

  const testLoopTrainingMelodyA = {
        timeline: [createSequenceLoopMelodyA(cfg.testSequences)],
        data: {
            trialNumber: cfg.trialNumber,
            keyLabel: cfg.tresponseMapA,
            trialType: "test melodyA",
            counterBalance: condition_number,
            ID: tvid
        },
        on_timeline_start: function () {
            cfg.currentIndex = 0; // Reset index
            cfg.loopCounter = 0; // Reset counter
        }
    };

       const testLoopTrainingMazeA = {
            timeline: [
                createSequenceLoopA(), // Main sequence loop
                finalSequenceImageTrialA, // Final image display after each sequence
            ],
            repetitions: cfg.testSequences, // Number of sequences
            data: {
                keyLabel: cfg.responseMapA,
                trialType: "Maze Training",
                counterBalance: condition_number,
                ID: tvid
            },
            on_timeline_start: function () {
                cfg.currentIndex = 0; // Reset index
                cfg.loopCounter = 0; // Reset counter
            }
        };

    const testLoopTraining = {
        timeline: condition_number % 2 === 0 ?
            [testLoopTrainingMelodyA, 
            countdownTimer(cfg.breakTime), 
            testLoopTrainingMazeA,  
            countdownTimer(cfg.breakTime)] :
            [
            testLoopTrainingMazeA,  
            countdownTimer(cfg.breakTime),
            testLoopTrainingMelodyA, 
            countdownTimer(cfg.breakTime)
        ], 
        repetitions: cfg.testTrials, // Number of reps
        data: function () {
            return {
                trialNumber: cfg.trialNumber,
                counterBalance: condition_number,
                ID: tvid
            };
        },
        on_timeline_start: function () {
            cfg.currentIndex = 0; // Reset index
            cfg.loopCounter = 0; // Reset counter
        },
        on_finish: (data) => {
            cfg.trialNumber++; // Increment trialNumber at the end of each trial
        }
    };

    export { testLoopTraining };