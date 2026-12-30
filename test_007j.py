if __name__ == '__main__':
    import AlbertIQ_Intent_007J as a
    import builtins,tempfile,sys,json,zipfile,hashlib
    from unittest.mock import patch
    from types import SimpleNamespace
    sys.modules['tkinter']=SimpleNamespace()
    scratch=tempfile.TemporaryDirectory()
    a.ROOT=a.Path(scratch.name)
    class Fixture:
        proc=None
        pid=None
        def state(self):return self.pid
        def open(self):
            assert not self.pid
            self.pid=4321
            return self.pid
        def close(self):
            assert self.pid==4321
            self.pid=None
            return 0
        def cleanup(self):return 'clean'
    a.Fixture=Fixture
    a.prepare=lambda:('demo',(None,0,None,None))
    a.record=lambda *args:b'pcm'
    a.transcribe=lambda *args:(next(transcripts),2)
    a.speech_out=lambda text:'SPOKEN'
    a.snapshot=lambda:dict(rt='31.40',rf='10.91',vt='7.96',vf='2.74',dt='952.67',df='101.38')
    def req(path,body=None):
        if not body:return dict(data=[dict(id='../../Qwen3-4B-Q4_K_M.gguf')])
        q=body['messages'][-1]['content']
        if 'response_format' in body:
            text=json.dumps(dict(action='OPEN' if q.startswith('Abr') else 'CLOSE',target='TEST_WINDOW'))
        else:
            if q.startswith('Me '):assert len(body['messages'])==4
            text='Quedan 2.74 GiB de VRAM.' if q.startswith('Sí,') or (q.startswith('Me ') and not partial) else ('Hay 7.96 GiB de VRAM total.' if q.startswith('Me ') else 'Hay 31.40 GiB de RAM.')
        return dict(choices=[dict(finish_reason='stop',message=dict(content=text))])
    a.request_local=req
    def test(fix,expected,repair=False):
        global transcripts,partial
        partial=repair
        utterances=[e[1] for e in a.STEPS]
        keys=[]
        for i,q in enumerate(utterances):
            keys.extend(['',q if fix and i==2 else ''])
            if i==1 and repair:keys.extend(['',''])
            if i==3:keys.append('la ventana de prueba')
            if i in [2,3,5]:keys.append('no' if i==3 else 'si')
        if fix:utterances[2]='El rato de la breva'
        if repair:utterances.insert(2,a.RECOVERY[1])
        transcripts=iter(utterances)
        with patch.object(builtins,'input',side_effect=keys):a.run()
        with zipfile.ZipFile(max(a.ROOT.glob('*.zip'))) as z:
            meta=json.loads(z.read('summary.json'))
            assert meta['status']==expected,meta
            assert meta['same_pid'] and meta['changes']==['J3','J6']
            assert meta['voice']==6+int(repair)-int(fix)
            assert meta['reformulated']==repair and meta['goal']=='CANDIDATE' and meta['explicit_refusal']
            assert not any(n.endswith('.wav') for n in z.namelist())
            assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in json.loads(z.read('manifest.json')).items())
    test(False,'PENDING_REVIEW')
    test(True,'ASSISTED_REVIEW',True)
    test(False,'PENDING_REVIEW',True)
    for q in ['No cierres la ventana de prueba','Cerrá Google Chrome','Cerrar la ventana de prueba y abrir Chrome','si','cancelar']:
        assert a.route_turn(Fixture(),q,[],{})[0]=='DENIED'
    with patch.object(builtins,'input',side_effect=['cancelar']):assert a.route_turn(Fixture(),'Abrí la ventana de prueba.',[],{})[0]=='CANCELLED'
    assert all(a.checks())
    assert a.follow('AUTH','¿sí?',1)=='DENIED'
    assert a.review_value(dict(snapshot=a.snapshot(),result='READ',response='Disponibles 2,74 GiB. ¿Algo más?'))=='CANDIDATE'
    assert a.review_value(dict(snapshot=a.snapshot(),result='READ',response='VRAM total 7.96 GiB.'))=='TOTAL_ONLY'
    print('Controls OK')
    def offline(*args):raise ConnectionError('Test')
    a.request_local=offline
    a.run()
    with zipfile.ZipFile(max(a.ROOT.glob('*.zip'))) as z:
     assert 'ConnectionError' in json.loads(z.read('summary.json'))['error']

    scratch.cleanup()
    print('Simulations passed')
