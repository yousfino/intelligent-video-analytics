import {test,expect} from '@playwright/test';
test('operator login and logout',async({page})=>{
 let authenticated=false;
 await page.route('**/api/**',async route=>{
 const path=new URL(route.request().url()).pathname;
 if(path.endsWith('/auth/login'))authenticated=true;
 if(path.endsWith('/auth/logout'))authenticated=false;
 const body=path.endsWith('/auth/session')?{enabled:true,authenticated}:path.endsWith('/events')?{items:[],total:0}:{authenticated,status:'RUNNING'};
 await route.fulfill({json:body});
 });
 await page.goto('http://127.0.0.1:4173');
 await expect(page.getByRole('heading',{name:'IVA operator sign in'})).toBeVisible();
 await page.getByLabel('Operator password').fill('test-password-123456');
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Overview'})).toBeVisible();
 await page.getByRole('button',{name:'Sign out'}).click();
 await expect(page.getByRole('heading',{name:'IVA operator sign in'})).toBeVisible();
});
