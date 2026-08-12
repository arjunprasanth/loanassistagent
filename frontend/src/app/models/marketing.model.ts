export interface CarMarketingRequest {
  make: string;
  model: string;
  year: number;
}

export interface CarMarketingResponse {
  car_info: string;
  email_copy: string;
  social_media_copy: string;
  web_copy: string;
}
