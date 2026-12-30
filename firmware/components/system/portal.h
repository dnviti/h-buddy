#pragma once
// Portal DNS: answers every name with the board address, so the phone opens the page by itself.
void portal_dns_start();
void portal_dns_stop();
// Network scan in progress: while it lasts no connection is attempted.
bool network_scan_in_progress();
void network_scan_done();
