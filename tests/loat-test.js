import http from "k6/http";
import {check, sleep} from "k6";

export const options = {
    stages: [
        { duration: "5s", target: 10 },
        { duration: "3s", target: 0 },
        { duration: "5s", target: 100 },
        { duration: "5s", target: 1500 },
        { duration: "10s", target: 100 },
    ],
    thresholds: {
        http_req_duration: ["p(95)<500"],
        http_req_failed: ["rate<0.01"],
    },
}

export default function() {
    const res = http.get("http://localhost:8000/");
    check(res, {
        "status 200": (r) => r.status === 200,
    });
    sleep(1);
}