// config.js

export const config = {
  // Sequence & loop counters
  currentIndex: 0,
  loopCounter: 0,

  // Trial counts
  warmupTrials: 1, // 1 - half the normal because of both melody and maze
  trainingTrials: 6, // 6 - half the normal because of both melody and maze
  testTrials: 1, // 1 -  half the normal because of both melody and maze

  // Sequence repetitions
  warmupTrainingSequences: 1, //1
  warmupTestSequences: 1, // 1 -  half the normal because of both melody and maze
  trainingSequences: 10, // 10
  testSequences: 10, // 10

  // Timing
  timeLimit: 900000,   // math problems (900000 ms - 15 min)
  isiDuration: 20,    // maze ISI 150 ms
  breakTime: 10,       // break between trials (sec)

  // Key‐note mapping
  responseMapA: ['a','s','d','f'],
  handForTaskA: 'Left',
  colorForTaskA: 'blue',

  // Experiment flow
  sequenceNumber: 1,
  trialNumber: 0,
  firstSequence: undefined, 

  // Prolific
  prolificCompletionUrl: 'about:blank',

  // Audio check answers & cache
  audioCheckAnswer1: 'doctor',
  audioCheckAnswer2: 'test',
  audioCache: {},

  // Sound‐loop tracking
  currentMappingIndex: 0,
  totalTrials: 0,
  correctTrials: 0,
  consecutivePerfectLoops: 0,
  totalLoops: 0,
  totalSoundLoops: 0
};
