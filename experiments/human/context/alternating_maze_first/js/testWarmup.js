import {createSequenceLoopMelodyA} from './melodySequence.js';
import {testWarmupMazeA} from './mazeSequence.js';
import {config as cfg} from './config.js';
import {tvid} from './id.js'
import {countdownTimer} from './timer.js';

const testWarmup = {
        timeline: [
            createSequenceLoopMelodyA(cfg.warmupTestSequences),
            testWarmupMazeA],
        data: {
            keyLabel: cfg.responseMapA,
            trialType: "test warmupA",
            counterBalance: cfg.condition_number,
            ID: tvid
        },
        on_timeline_start: function () {
            cfg.currentIndex = 0; // Reset index
            cfg.loopCounter = 0; // Reset counter
        },
        on_finish: (data) => {
            data.trialNumber = trialNumber;
        }
    };

    const testWarmupA = {
        timeline: [testWarmup, countdownTimer(cfg.breakTime)],
        repetitions: cfg.warmupTestTrials,
        data: function () {
            return {
                trialNumber: cfg.trialNumber,
                counterBalance: cfg.condition_number,
                ID: tvid
            };

        },
        on_timeline_start: function () {
            cfg.currentIndex = 0; // Reset index
            cfg.loopCounter = 0; // Reset counter
            cfg.trialNumber++;
        },
        on_finish: (data) => {
            cfg.trialNumber++; // Increment trialNumber at the end of each trial
        }
    };

    export {testWarmupA}