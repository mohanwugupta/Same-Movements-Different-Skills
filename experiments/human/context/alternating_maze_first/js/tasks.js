import {config as cfg} from './config.js';
import * as helper from './helper.js';
import * as instr from './instructions.js';
import * as id from './id.js';
import {warmUpLoopTrainingMelodyA} from './melodyWarmup.js';
import {warmUpLoopTrainingMazeA} from './mazeWarmup.js';
import {countdownTimer} from './timer.js';
import {loopUntilTimeElapsed} from './math.js';
import {testLoopTraining} from './testTrials.js';
import {trialLoopTraining} from './trainingTrials.js';
import {testWarmupA} from './testWarmup.js';
import * as survey from './survey.js';
import {noteAudioLearningPhaseA} from './noteAudioLearning.js'

export function buildTimeline() {
  const timeline = [];

 let pavlovia_init = {
        type: jsPsychPavlovia,
        command: "init"
    };

  /* finish connection with pavlovia.org */
  var pavlovia_finish = {
    type: jsPsychPavlovia,
    command: "finish",
    participantId: id.tvid
  };  

  // 1. Pavlovia init
  timeline.push(pavlovia_init);

  // 2. Preload audio
  timeline.push({ type: jsPsychPreload, preload_function: helper.preloadAudio });

  timeline.unshift(helper.preloadAudioStep);

  // 3. Audio check
  timeline.push(instr.audioCheck1);

  // 4. General instructions
  timeline.push(instr.generalInstructions);

  // Maze instructions
  timeline.push(instr.instructionsMaze);
  
  // Maze warmup
  timeline.push(instr.warmupInstructionsMaze, warmUpLoopTrainingMazeA , countdownTimer(cfg.breakTime));

  // Melody instructions
  timeline.push(instr.instructionsMelody);

    // Mapping notes to keys
  timeline.push(noteAudioLearningPhaseA);

   // Melody warmup
  timeline.push(instr.warmupInstructionsMelody, warmUpLoopTrainingMelodyA, countdownTimer(cfg.breakTime));

  // start experiment instructions
  timeline.push(instr.startExperimentInstructions);

  // training trials
  timeline.push(trialLoopTraining);

  timeline.push(instr.audioCheck2);

  // retention interval start
  timeline.push(instr.additionExperimentInstructions);
  
  timeline.push(loopUntilTimeElapsed);

  timeline.push(...instr.testInstructions);

  // test warmup and test loop
  timeline.push(testWarmupA, testLoopTraining);


  // end of experiment surveys
  timeline.push(
    survey.sequenceRecallMelodyA,
    survey.music_training_question,
    survey.demos,
    { type: jsPsychPavlovia, command: 'finish', participantId: id.tvid },
    survey.debrief);

    return timeline;

}

