/*

*/

int segmentPins[1][4] = {
  {11,10,9,8},   // Tube 1
};

boolean segments[10][4] = {
  {0, 0, 0, 0}, // 0
  {0, 0, 0, 1}, // 1
  {0, 0, 1, 0}, // 2
  {0, 0, 1, 1}, // 3
  {0, 1, 0, 0}, // 4
  {0, 1, 0, 1}, // 5
  {0, 1, 1, 0}, // 6
  {0, 1, 1, 1}, // 7
  {1, 0, 0, 0}, // 8
  {1, 0, 0, 1}  // 9
};

void setup() {

  Serial.begin(9600);
 
  for (int i = 0; i < 1; i++) {
    for (int j = 0; j < 4; j++) {
      pinMode(segmentPins[i][j], OUTPUT);
    }
  }
 
}
 
void loop() {
  
  for (int i = 0; i < 10; i++) {
    nixieDrive(0,i);
    delay(1000); // Delay for 1 second before displaying the next number
  }
}

void nixieDrive(int tubeNumber, int tubeValue) {
  // If something is coming in on the serial line, it's
  // a time correction so set the clock accordingly.

  // Set the segment pins to display the number
  for (int j = 0; j < 4; j++) {
    // Determine whether the current segment should be on or off based on the number
    boolean segmentState = segments[tubeValue][j];
    Serial.print(tubeValue);
    Serial.print(segmentPins[tubeNumber][j]);
    Serial.println(segmentState);
    digitalWrite(segmentPins[tubeNumber][j], segmentState);
 
  }
}

