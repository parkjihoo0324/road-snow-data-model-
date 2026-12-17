// S: snow/slush on road, N: no snow, U: uncertain.
char state = 'U';
unsigned long lastMessage = 0;
bool received = false;

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, LOW);
  Serial.begin(9600);
}

void loop() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == 'S' || c == 'N' || c == 'U') {
      state = c;
      lastMessage = millis();
      received = true;
    }
  }
  bool fresh = received && (millis() - lastMessage < 3000UL);
  digitalWrite(LED_BUILTIN, fresh && state == 'S' ? HIGH : LOW);
}
