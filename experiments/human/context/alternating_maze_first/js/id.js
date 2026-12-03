// grab participant ID for data saving and counterbalancing
// there are two vars to counterbalance, which sequence starts first (close vs. OG) and which keys are assigned to each sequence (1-4 vs. Z-V)
// let participant_id;
// Get condition_number from URL (Prolific, Pavlovia, or other recruitment platforms)
var urlParams = new URLSearchParams(window.location.search);
// let condition_number = parseInt(urlParams.get("condition"));
let condition_number = 1;
// If no condition number is assigned, assign one randomly
// if (isNaN(condition_number)) {
//     condition_number = Math.floor(Math.random() * 4);
// }
console.log("Assigned Condition Number:", condition_number);
var url_string = window.location;
var url = new URL(url_string);
var tvid = url.searchParams.get("id");

// Function to generate the random code for SONA participant to send
function generateRandomCode() {
    const randomNumber = Math.floor(1000 + Math.random() * 9000); // 4-digit number
    return `MG${randomNumber}55`;
}

const randomCode = generateRandomCode();

// for SONA
//export let tvid = randomCode;

// for Prolific
export {tvid}

export {
    urlParams,
    condition_number,
    url_string,
    url,
    generateRandomCode,
    randomCode
};