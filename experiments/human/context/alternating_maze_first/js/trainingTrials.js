import {trialLoopTrainingMelodyA} from './melodySequence.js';
import {trialLoopTrainingMazeA} from './mazeSequence.js';
import {config as cfg} from './config.js';
import {condition_number} from './id.js'
import {countdownTimer} from './timer.js'


const trialLoopTraining = {
        repetitions: cfg.trainingTrials,
        timeline: condition_number % 2 === 0 ?
        [trialLoopTrainingMelodyA,
        countdownTimer(cfg.breakTime), 
        trialLoopTrainingMazeA,
        countdownTimer(cfg.breakTime)] :
        [trialLoopTrainingMazeA,
        countdownTimer(cfg.breakTime),
        trialLoopTrainingMelodyA,
        countdownTimer(cfg.breakTime)],
        data: function () {
            return {
                trialNumber: cfg.trialNumber,
                counterBalance: condition_number,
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

    export {trialLoopTraining};