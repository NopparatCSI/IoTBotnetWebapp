const renamed: Record<string, string> = {
  'review-queue': 'reviews',
  comparisons: 'ml/comparisons',
  models: 'ml/models',
  evaluations: 'ml/evaluations',
  admin: 'admin/users',
  system: 'admin/system',
  monitoring: 'admin/monitoring',
};

export function appPath(route: string) {
  const [section, ...tail] = route.split('/');
  return '/app/' + [renamed[section] ?? section, ...tail].join('/');
}

export function safeDestination(value: string | null) {
  const route = /^\/app(?:\/(?:overview|account|guide|notifications|reports|exports|views|cases(?:\/[a-zA-Z0-9_-]+)?|reviews(?:\/[a-zA-Z0-9_-]+)?|analyses(?:\/[a-zA-Z0-9_-]+)?|ml\/(?:models|evaluations|comparisons)|admin\/(?:users|system|monitoring)))?$/;
  return value && route.test(value) ? value : '/app/overview';
}

export function loginPath(destination: string, expired = false) {
  const params = new URLSearchParams({next: safeDestination(destination)});
  if (expired) params.set('expired', '1');
  return '/login?' + params.toString();
}
