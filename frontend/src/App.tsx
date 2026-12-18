import { useState } from 'react';
import { HomePage } from './pages/HomePage.tsx';
import { LoginPage } from './pages/LoginPage.tsx';
import { RegisterPage } from './pages/RegisterPage.tsx';

type View = 'home' | 'login' | 'register';

export default function App() {
  const [view, setView] = useState<View>('home');

  if (view === 'login') {
    return (
      <LoginPage
        onNavigateRegister={() => setView('register')}
        onBackHome={() => setView('home')}
      />
    );
  }

  if (view === 'register') {
    return (
      <RegisterPage
        onNavigateLogin={() => setView('login')}
        onBackHome={() => setView('home')}
      />
    );
  }

  return (
    <HomePage
      onNavigateLogin={() => setView('login')}
      onNavigateRegister={() => setView('register')}
    />
  );
}
