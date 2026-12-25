// Four multiplexed IN-12A tubes behind one K155ID1, driven by timer 1.
#pragma once
#include <Arduino.h>

const uint8_t BLANK = 10;

void displayBegin();                    // starts the scan with all tubes dark
void displayShow(uint8_t n1, uint8_t n2, uint8_t n3, uint8_t n4);  // 0-9 or BLANK, left to right
void displayLit(bool on);               // off = no anode is ever driven. Takes effect immediately
uint8_t displayTicks();                 // counts slots, proves that the interrupt is alive
