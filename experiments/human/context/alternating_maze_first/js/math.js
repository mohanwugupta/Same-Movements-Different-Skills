import {config as cfg} from './config.js';

// Addition min and max values
const addendMin = 10;
const addendMax = 99;

// generate numbers to add together for 5 minute retention interval
let sum1 = [],
    sum2 = [],
    min = 10,
    max = 99,
    qty = 1000,
    ii = 0,
    num,
    add1,
    add2,
    additionCounter = 0,
    startTime = null,
    elapsedTime;

// fill sum1 & sum2
while (ii < qty) {
  num = Math.floor(Math.random() * (max - min + 1)) + min;
  sum1[ii++] = num;
}
ii = 0;
while (ii < qty) {
  num = Math.floor(Math.random() * (max - min + 1)) + min;
  sum2[ii++] = num;
}

// function to get the next pair
function additionItems() {
  add1 = sum1[additionCounter];
  add2 = sum2[additionCounter];
  additionCounter++;
  return [add1, add2];
}

// initialize globals
let global_add1, global_add2, global_correctAnswer;
[global_add1, global_add2] = additionItems();

const additionTask = {
  type: jsPsychSurveyHtmlForm,
  preamble: `<p>Add the two numbers and enter the answer:</p>`,
  on_start: () => {
    if (!startTime) startTime = Date.now();
    [global_add1, global_add2] = additionItems();
    global_correctAnswer = global_add1 + global_add2;
  },
  html: () => {
    return `<p>${global_add1} + ${global_add2} = 
             <input type="text" id="test-resp-box" name="response" size="10" required></p>`;
  },
  autofocus: 'test-resp-box',
  data: () => ({
    trialType: "addition",
    add1: global_add1,
    add2: global_add2,
    correctAnswer: global_correctAnswer,
    // ... any other metadata ...
  }),
  on_finish: data => {
    let resp = parseInt(data.response?.response?.trim(), 10);
    data.addResponse = isNaN(resp) ? NaN : resp;
    data.correct = data.addResponse === data.correctAnswer;
  }
};

const loopUntilTimeElapsed = {
  timeline: [ additionTask ],
  loop_function: () => {
    elapsedTime = Date.now() - startTime;
    return elapsedTime < cfg.timeLimit;
  }
};


// 2) Bulk export at the bottom

export {
  loopUntilTimeElapsed
};
