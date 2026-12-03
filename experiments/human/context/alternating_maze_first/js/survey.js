import {config as cfg} from './config.js';

// 1) Define without exports
const sequenceRecallMelodyA = {
  type: jsPsychSurveyHtmlForm,
  preamble: `<p>Can you type out the solution you learned for ${cfg.responseMapA
    .map((key) => `<li><strong style="color: blue;">${key.toUpperCase()}</strong></li>`)
    .join('')}
?</p>
<p>Please enter the keys in the correct order.</p>`,
  html: `<input type="text" id="sequence-response" name="sequence" style="width: 80%; font-size: 16px;" required>`,
  autofocus: "sequence-response",
  button_label: "Submit",
  data: {
    trialType: "sequence_recall"
  }
};

const music_training_question = {
  type: jsPsychSurveyHtmlForm,
  preamble: "<p>Have you had prior music training in reading staff notation?</p>",
  html: `
    <label><input type="radio" name="music_training" value="No" required> No</label><br>
    <label><input type="radio" name="music_training" value="Yes"> Yes</label><br>
    <label>If yes, how many years? 
      <input type="number" id="years_training" name="years_training" min="0" max="100" step="1" disabled>
    </label>
  `,
  required: true,
  on_load: () => {
    document
      .querySelectorAll('input[name="music_training"]')
      .forEach((elem) =>
        elem.addEventListener("change", function () {
          document.getElementById("years_training").disabled = this.value !== "Yes";
        })
      );
  }
};

const demos = {
  type: jsPsychSurveyHtmlForm,
  preamble: `<p>Enter your demographic information below:</p>`,
  html: `
    <p>Did you hear the musical notes when you pressed keys during the trial? 
      <input type="radio" name="musicHeard" value="yes" required> Yes
      <input type="radio" name="musicHeard" value="no" required> No
    </p>
    <p>Age: <input id="age" name="age" type="number" required></p>
    <p>Sex assigned at birth: 
      <input type="radio" name="sex" value="male" required> Male
      <input type="radio" name="sex" value="female" required> Female
    </p>
    <p>Did anything unusual happen during the experiment?</p>
    <textarea name="comments"></textarea>
  `,
  on_load: () => {
    const ageInput = document.getElementById("age");
    const sexInputs = document.getElementsByName("sex");
    const continueButton = document.getElementById("jspsych-survey-html-form-next");
    continueButton.style.display = "none";
    const checkForm = () => {
      const filledAge = ageInput.value !== "";
      const filledSex = Array.from(sexInputs).some((i) => i.checked);
      continueButton.style.display = filledAge && filledSex ? "flex" : "none";
    };
    ageInput.addEventListener("input", checkForm);
    sexInputs.forEach((i) => i.addEventListener("change", checkForm));
  }
};

const debrief = {
  type: jsPsychHtmlButtonResponse,
  stimulus: () =>
    `
    <p>Please read the debriefing form below.</p>
    <p>Please click continue to receive your payment automatically.</p>
    <p>Or use completion code: CA16XG1Q</p>
    <iframe src="mg9965_debriefing.pdf" width="100%" height="600px" style="border: none;"></iframe>
  `,
  choices: ["Continue"],
  trial_duration: null
};

// 2) Bulk export
export {
  sequenceRecallMelodyA,
  music_training_question,
  demos,
  debrief
};

