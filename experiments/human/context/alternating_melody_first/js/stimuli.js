let stimuliMelodySequenceA = [
    { image: "simpleNotesSVGs/sequence/AF/note1.svg", key: "s" },
    { image: "simpleNotesSVGs/sequence/AF/note2.svg", key: "a" },
    { image: "simpleNotesSVGs/sequence/AF/note3.svg", key: "f" },
    { image: "simpleNotesSVGs/sequence/AF/note4.svg", key: "s" },
    { image: "simpleNotesSVGs/sequence/AF/note5.svg", key: "d" },
    { image: "simpleNotesSVGs/sequence/AF/note6.svg", key: "a" },
    { image: "simpleNotesSVGs/sequence/AF/note7.svg", key: "f" },
    { image: "simpleNotesSVGs/sequence/AF/note8.svg", key: "d" }
];

let exampleMelodySequenceA = [
    { image: "simpleNotesSVGs/example/AF/note1.svg", key: "d" },
    { image: "simpleNotesSVGs/example/AF/note2.svg", key: "f" },
    { image: "simpleNotesSVGs/example/AF/note3.svg", key: "a" },
    { image: "simpleNotesSVGs/example/AF/note4.svg", key: "d" },
    { image: "simpleNotesSVGs/example/AF/note5.svg", key: "s" },
    { image: "simpleNotesSVGs/example/AF/note6.svg", key: "f" },
    { image: "simpleNotesSVGs/example/AF/note7.svg", key: "a" },
    { image: "simpleNotesSVGs/example/AF/note8.svg", key: "s" }
];

let stimuliMazeSequenceA = [
    { image: "../../../assets/mazeImages/sequence/AF/M1.svg", key: "s" },
    { image: "../../../assets/mazeImages/sequence/AF/M1.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/sequence/AF/M2.svg", key: "a" },
    { image: "../../../assets/mazeImages/sequence/AF/M2.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/sequence/AF/M3.svg", key: "f" },
    { image: "../../../assets/mazeImages/sequence/AF/M3.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/sequence/AF/M4.svg", key: "s" },
    { image: "../../../assets/mazeImages/sequence/AF/M4.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/sequence/AF/M5.svg", key: "d" },
    { image: "../../../assets/mazeImages/sequence/AF/M5.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/sequence/AF/M6.svg", key: "a" },
    { image: "../../../assets/mazeImages/sequence/AF/M6.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/sequence/AF/M7.svg", key: "f" },
    { image: "../../../assets/mazeImages/sequence/AF/M7.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/sequence/AF/M8.svg", key: "d" },
    { image: "../../../assets/mazeImages/sequence/AF/M8.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/sequence/AF/M9.svg", key: "NA" },
];


let exampleMazeSequenceA = [
    { image: "../../../assets/mazeImages/example/AF/M1.svg", key: "d" },
    { image: "../../../assets/mazeImages/example/AF/M1.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/example/AF/M2.svg", key: "f" },
    { image: "../../../assets/mazeImages/example/AF/M2.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/example/AF/M3.svg", key: "a" },
    { image: "../../../assets/mazeImages/example/AF/M3.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/example/AF/M4.svg", key: "d" },
    { image: "../../../assets/mazeImages/example/AF/M4.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/example/AF/M5.svg", key: "s" },
    { image: "../../../assets/mazeImages/example/AF/M5.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/example/AF/M6.svg", key: "f" },
    { image: "../../../assets/mazeImages/example/AF/M6.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/example/AF/M7.svg", key: "a" },
    { image: "../../../assets/mazeImages/example/AF/M7.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/example/AF/M8.svg", key: "s" },
    { image: "../../../assets/mazeImages/example/AF/M8.5.svg", key: "NA" },
    { image: "../../../assets/mazeImages/example/AF/M9.svg", key: "NA" },
];


const audioPaths = {
    noteC5: 'noteAudios/C5.mp3',
    noteE5: 'noteAudios/E5.mp3',
    noteG5: 'noteAudios/G5.mp3',
    noteC6: 'noteAudios/C6.mp3'
};

const noteAssignments = [
    "noteAudios/C5.mp3",
    "noteAudios/E5.mp3",
    "noteAudios/G5.mp3",
    "noteAudios/C6.mp3"
];

const audioMappingA = [
    { key: "a", audio: "noteAudios/C5.mp3" },
    { key: "s", audio: "noteAudios/E5.mp3" },
    { key: "d", audio: "noteAudios/G5.mp3" },
    { key: "f", audio: "noteAudios/C6.mp3" }
];

const responseMapA = ["a", "s", "d", "f"];
const notePaths1 = {
    [responseMapA[0]]: noteAssignments[0], // First key -> C5
    [responseMapA[1]]: noteAssignments[1], // Second key -> E5
    [responseMapA[2]]: noteAssignments[2], // Third key -> G5
    [responseMapA[3]]: noteAssignments[3]  // Fourth key -> C6
};

export {
    stimuliMelodySequenceA,
    exampleMelodySequenceA,
    stimuliMazeSequenceA,
    exampleMazeSequenceA,
    audioPaths,
    noteAssignments,
    responseMapA,
    notePaths1,
    audioMappingA
};