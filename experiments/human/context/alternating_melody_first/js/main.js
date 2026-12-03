import { buildTimeline } from './tasks.js';

const jsPsychInstance = initJsPsych({
  on_finish: () => {
    // if you kept a finish trial with `data: { command: 'finish', participantId: tvid }`
    const finish = jsPsychInstance.data.get().filter({ command: 'finish' }).values()[0];
    window.location.href = finish.participantId;
  }
});
window.jsPsych = jsPsychInstance;

const experimentTimeline = buildTimeline();
jsPsychInstance.run(experimentTimeline);