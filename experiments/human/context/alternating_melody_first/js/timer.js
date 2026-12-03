export function countdownTimer(duration) {
  return {
    type: jsPsychHtmlKeyboardResponse,
    stimulus: () => `<div id="countdown" style="font-size:48px;">${duration}</div>`,
    choices: 'NO_KEYS',
    trial_duration: duration*1000,
    on_load: () => {
      let count = duration;
      const el = document.getElementById('countdown');
      const interval = setInterval(() => {
        count--; if (el) el.textContent = count;
        if (count<=0) clearInterval(interval);
      }, 1000);
    }
  };
}
